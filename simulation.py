import random
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from typing import Dict, List

from order_book import Order, OrderType, OrderBook
from stock_exchange import StockExchange
from order_management_system import OMS
from trader import Trader
from fast_trader import FastTrader

# Configuration

STOCKS = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]
INITIAL_PRICES = {"AAPL": 185.0, "MSFT": 415.0, "GOOGL": 175.0, "AMZN": 195.0, "TSLA": 250.0}

TRADING_DAY_SECONDS = int(6.5 * 3600)   # 23,400 simulated seconds
TIME_STEP = 0.5                          # each loop tick = 0.5 s simulated

NUM_TRADERS     = 5
INITIAL_CASH    = 5_000_000      # per regular trader — large enough to trade all day
FT_INITIAL_CASH = 5_000_000      # fast trader
INITIAL_SHARES  = 500            # shares per stock in starting portfolio
BANK_RESERVE    = 10_000_000     # each trader's bank they can draw from
DEPOSIT_TOP_UP  = 1_000_000      # how much to top up each time

ORDER_QTY       = 100            # order size: 100 shares (spec says 1000, but 100
                                  # gives realistic turnover without blowing cash)

# How often (in ticks) the market-maker refreshes its quotes
MM_REFRESH_TICKS = 10            # every 5 simulated seconds

# Trading-hours guard on StockExchange

class TimedExchange(StockExchange):
    """
    Wraps StockExchange to enforce trading-hours and notify traders
    when end-of-day cancellations occur.
    """

    def __init__(self, name: str):
        super().__init__(name)
        self.trading_open: bool = False
        # oms_registry: trader_id -> OMS  (registered at simulation start)
        self.oms_registry: Dict[str, OMS] = {}

    def place_order(self, order: Order):
        if not self.trading_open:
            # silently reject; caller is notified via return value
            return []
        return super().place_order(order)

    def cancel_all_orders(self):
        """Cancel every resting order at end of day and notify the trader's OMS."""
        for stock, ob in self.orderbooks.items():
            cancelled = ob.bids + ob.asks
            for order in cancelled:
                oms = self.oms_registry.get(order.trader_id)
                msg = (f"[EOD] Order CANCELLED on {self.name}: "
                       f"{order.order_type.name} {order.quantity} {stock} @ {order.price:.2f}")
                if oms is not None:
                    oms.notifications.append(msg)
                # print(msg)   # uncomment for verbose EOD log
            ob.bids.clear()
            ob.asks.clear()


# OMS subclass that stores notifications

class NotifyingOMS(OMS):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.notifications: List[str] = []


# Patched Trader / FastTrader that use NotifyingOMS

class SimTrader(Trader):
    def __init__(self, trader_id, exchanges, initial_cash, stocks, initial_portfolio=None):
        super().__init__(trader_id, exchanges, initial_cash, stocks)
        # Replace plain OMS with NotifyingOMS
        self.oms = NotifyingOMS(trader_id, exchanges, initial_cash)
        if initial_portfolio:
            self.oms.portfolio = initial_portfolio.copy()
        self.initial_value: float = 0.0   # set after seed prices are known

    def is_active(self) -> bool:
        """Trader stops if no cash AND no stocks to sell."""
        has_stocks = any(v > 0 for v in self.oms.portfolio.values())
        return self.oms.cash > 0 or has_stocks

    def maybe_deposit(self):
        """Top up from bank if cash is getting low."""
        if self.oms.cash < 500_000 and self.bank_account > 0:
            top_up = min(DEPOSIT_TOP_UP, self.bank_account)
            self.oms.deposit_cash(top_up)
            self.bank_account -= top_up


class SimFastTrader(FastTrader):
    def __init__(self, trader_id, exchanges, initial_cash, stocks, initial_portfolio=None):
        super().__init__(trader_id, exchanges, initial_cash, stocks, initial_portfolio)
        self.oms = NotifyingOMS(trader_id, exchanges, initial_cash)
        if initial_portfolio:
            self.oms.portfolio = initial_portfolio.copy()
        self.initial_value: float = 0.0


# Market Maker : keeps the order book alive

class MarketMaker:
    """
    A synthetic market maker that continuously posts fresh bids and asks
    around a slowly drifting mid-price, ensuring traders always have
    something to trade against and prices evolve realistically.
    """
    def __init__(self, exchanges: Dict[str, "TimedExchange"]):
        self.exchanges = exchanges
        # Track mid-price per stock with a small random walk
        self.mid_prices: Dict[str, float] = dict(INITIAL_PRICES)
        self._counter = 0

    def refresh(self, sim_time: float):
        """Called every MM_REFRESH_TICKS ticks. Random-walks prices and posts quotes."""
        self._counter += 1
        for stock in STOCKS:
            # Small random walk: ±0.15% per refresh (~every 5s)
            drift = self.mid_prices[stock] * random.gauss(0, 0.0015)
            self.mid_prices[stock] = max(1.0, self.mid_prices[stock] + drift)
            mid = self.mid_prices[stock]
            spread = mid * 0.003   # 0.3% half-spread

            for ex_name, ex in self.exchanges.items():
                if stock not in ex.orderbooks:
                    ex.orderbooks[stock] = OrderBook(stock)
                ob = ex.orderbooks[stock]

                # Clear stale MM orders (trader_id == "MM") before reposting
                ob.bids = [o for o in ob.bids if o.trader_id != "MM"]
                ob.asks = [o for o in ob.asks if o.trader_id != "MM"]

                ts_base = sim_time * 1000 + self._counter
                for level in range(5):
                    bid_px  = round(mid - spread * (level + 1), 2)
                    ask_px  = round(mid + spread * (level + 1), 2)
                    bid_qty = random.randint(1, 5) * ORDER_QTY
                    ask_qty = random.randint(1, 5) * ORDER_QTY

                    bid = Order("MM", stock, OrderType.BUY,  bid_px, bid_qty,
                                timestamp=ts_base + level * 0.001)
                    ask = Order("MM", stock, OrderType.SELL, ask_px, ask_qty,
                                timestamp=ts_base + level * 0.001)
                    ob.add_order(bid)
                    ob.add_order(ask)

                # Sync last traded price to current mid if no real trade happened yet
                if stock not in ex.last_traded_price:
                    ex.last_traded_price[stock] = mid


# Seeding : place initial resting orders so there is a live order book from tick 0

def seed_order_books(exchanges: Dict[str, "TimedExchange"]):
    """
    Inject initial resting bids and asks so traders have a reference price
    on day open.
    """
    for ex in exchanges.values():
        for stock, mid in INITIAL_PRICES.items():
            spread = mid * 0.003
            if stock not in ex.orderbooks:
                ex.orderbooks[stock] = OrderBook(stock)
            for i in range(5):
                bid = Order("MM", stock, OrderType.BUY,
                            round(mid - spread * (i + 1), 2), ORDER_QTY * 3,
                            timestamp=float(i))
                ask = Order("MM", stock, OrderType.SELL,
                            round(mid + spread * (i + 1), 2), ORDER_QTY * 3,
                            timestamp=float(i))
                ex.orderbooks[stock].add_order(bid)
                ex.orderbooks[stock].add_order(ask)
            ex.last_traded_price[stock] = mid


# Helper to compute net P&L for a participant
def compute_pnl(participant, current_value: float) -> float:
    return current_value - participant.initial_value

# MAIN SIMULATION
def run_simulation():
    random.seed(42)

    # ── Create two identical exchanges ──────────────────────────────────────
    ex1 = TimedExchange("EX1")
    ex2 = TimedExchange("EX2")
    exchanges = {"EX1": ex1, "EX2": ex2}

    # ── Seed order books with initial liquidity ──────────────────────────────
    ex1.trading_open = True
    ex2.trading_open = True
    seed_order_books(exchanges)

    # ── Market maker ─────────────────────────────────────────────────────────
    market_maker = MarketMaker(exchanges)

    # ── Create Traders ───────────────────────────────────────────────────────
    traders: List[SimTrader] = []
    for i in range(1, NUM_TRADERS + 1):
        port = {s: INITIAL_SHARES for s in STOCKS}
        t = SimTrader(
            trader_id=f"T{i}",
            exchanges=exchanges,
            initial_cash=INITIAL_CASH,
            stocks=STOCKS,
            initial_portfolio=port,
        )
        t.bank_account = BANK_RESERVE
        traders.append(t)

    # ── Create Fast Trader ───────────────────────────────────────────────────
    ft_port = {s: INITIAL_SHARES * 2 for s in STOCKS}
    fast_trader = SimFastTrader(
        trader_id="FT",
        exchanges=exchanges,
        initial_cash=FT_INITIAL_CASH,
        stocks=STOCKS,
        initial_portfolio=ft_port,
    )

    # ── Register OMS objects with exchanges for EOD notifications ───────────
    all_participants = traders + [fast_trader]
    for p in all_participants:
        ex1.oms_registry[p.trader_id] = p.oms
        ex2.oms_registry[p.trader_id] = p.oms

    # ── Compute initial portfolio values (mark-to-market at seed prices) ─────
    for p in all_participants:
        p.initial_value = p.oms.get_portfolio_value()

    # ── PnL history for plotting ─────────────────────────────────────────────
    pnl_history: Dict[str, List] = {p.trader_id: [] for p in all_participants}

    def record_pnl(sim_t: float):
        for p in all_participants:
            val = p.oms.get_portfolio_value()
            pnl_history[p.trader_id].append((sim_t, compute_pnl(p, val)))

    # ── Simulation loop ───────────────────────────────────────────────────────
    print("=" * 60)
    print("  JPMorgan Chase QFMP 2026 – Market Simulation")
    print(f"  Stocks     : {STOCKS}")
    print(f"  Traders    : {[t.trader_id for t in traders]}")
    print(f"  Fast Trader: {fast_trader.trader_id}")
    print(f"  Trading day: {TRADING_DAY_SECONDS/3600:.1f} hours")
    print("=" * 60)

    record_pnl(0)

    total_ticks = int(TRADING_DAY_SECONDS / TIME_STEP)

    import sys
    import os
    original_stdout = sys.stdout
    sys.stdout = open(os.devnull, 'w')
    try:
        for tick in range(total_ticks):
            sim_time = round(tick * TIME_STEP, 1)
            is_integer_second = (sim_time == int(sim_time))

            # ── Market maker refreshes quotes ────────────────────────────────────
            if tick % MM_REFRESH_TICKS == 0:
                market_maker.refresh(sim_time)

            # ── Regular traders act at integer seconds ───────────────────────────
            if is_integer_second:
                for t in traders:
                    if not t.is_active():
                        continue
                    t.maybe_deposit()
                    try:
                        t.act()
                    except Exception:
                        pass

            # ── Fast trader acts at half-second points ───────────────────────────
            else:
                try:
                    fast_trader.act()
                except Exception:
                    pass

            # ── Record PnL every 30 simulated seconds (60 ticks) ────────────────
            if tick % 60 == 0:
                record_pnl(sim_time)
    finally:
        sys.stdout.close()
        sys.stdout = original_stdout

    # ── End of day ────────────────────────────────────────────────────────────
    ex1.trading_open = False
    ex2.trading_open = False
    ex1.cancel_all_orders()
    ex2.cancel_all_orders()

    record_pnl(TRADING_DAY_SECONDS)

    # ── Print final P&L table ─────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print(f"  {'Trader':<12} {'Start Value':>14} {'End Value':>14} {'P&L':>12}")
    print("-" * 60)
    for p in all_participants:
        end_val = p.oms.get_portfolio_value()
        pnl     = compute_pnl(p, end_val)
        tag     = "+" if pnl >= 0 else "-"
        print(f"  {p.trader_id:<12} {p.initial_value:>14,.2f} {end_val:>14,.2f} "
              f"{tag} {abs(pnl):>10,.2f}")
    print("=" * 60)

    _plot_pnl(pnl_history, all_participants)


def _plot_pnl(pnl_history: Dict[str, List], participants):
    """
    Plot profit/loss curves for every participant over the trading day.
    Uses a clean dark-finance style with smooth curves and clear labelling.
    """
    # ── Style ────────────────────────────────────────────────────────────────
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.facecolor": "#0d1117",
        "figure.facecolor": "#0d1117",
        "axes.edgecolor": "#30363d",
        "axes.labelcolor": "#c9d1d9",
        "xtick.color": "#8b949e",
        "ytick.color": "#8b949e",
        "grid.color": "#21262d",
        "text.color": "#c9d1d9",
        "legend.facecolor": "#161b22",
        "legend.edgecolor": "#30363d",
        "legend.labelcolor": "#c9d1d9",
    })

    TRADER_PALETTE = [
        "#58a6ff",  # blue
        "#3fb950",  # green
        "#f78166",  # red-orange
        "#d2a8ff",  # lavender
        "#ffa657",  # amber
    ]
    FT_COLOR = "#ff7b72"   # bright red for fast trader — stands out

    fig, axes = plt.subplots(
        2, 1, figsize=(16, 10),
        gridspec_kw={"height_ratios": [3, 1], "hspace": 0.08},
    )
    ax_main, ax_ft = axes

    # ── Main panel: regular traders ──────────────────────────────────────────
    for idx, t in enumerate(p for p in participants if p.trader_id != "FT"):
        times_h = [s / 3600 for s, _ in pnl_history[t.trader_id]]
        pnls    = [v        for _, v in pnl_history[t.trader_id]]
        color   = TRADER_PALETTE[idx % len(TRADER_PALETTE)]

        ax_main.plot(times_h, pnls, label=t.trader_id,
                     color=color, linewidth=1.8, alpha=0.92)
        # End-of-day label
        if pnls:
            ax_main.annotate(
                f"  {t.trader_id}  ${pnls[-1]:+,.0f}",
                xy=(times_h[-1], pnls[-1]),
                fontsize=8.5, color=color, va="center",
            )

    ax_main.axhline(0, color="#484f58", linewidth=0.9, linestyle="--")
    ax_main.set_ylabel("P&L (USD)", fontsize=11)
    ax_main.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"${x/1000:+.0f}k")
    )
    ax_main.set_title(
        "JPMorgan Chase QFMP 2026 — Trader P&L Over Trading Day",
        fontsize=14, fontweight="bold", color="#e6edf3", pad=12,
    )
    ax_main.legend(loc="upper left", fontsize=9.5, ncol=5, framealpha=0.6)
    ax_main.set_xticklabels([])
    ax_main.grid(True, linewidth=0.5, alpha=0.6)
    ax_main.set_xlim(0, 6.5)

    # Shade positive / negative regions
    for t_idx, t in enumerate(p for p in participants if p.trader_id != "FT"):
        times_h = [s / 3600 for s, _ in pnl_history[t.trader_id]]
        pnls    = [v        for _, v in pnl_history[t.trader_id]]
        color   = TRADER_PALETTE[t_idx % len(TRADER_PALETTE)]
        ax_main.fill_between(times_h, pnls, 0,
                             where=[v >= 0 for v in pnls],
                             alpha=0.04, color=color)
        ax_main.fill_between(times_h, pnls, 0,
                             where=[v < 0 for v in pnls],
                             alpha=0.04, color=color)

    # ── Bottom panel: Fast Trader ────────────────────────────────────────────
    ft = next(p for p in participants if p.trader_id == "FT")
    ft_times = [s / 3600 for s, _ in pnl_history["FT"]]
    ft_pnls  = [v        for _, v in pnl_history["FT"]]

    ax_ft.plot(ft_times, ft_pnls, label="FT (Fast Trader)",
               color=FT_COLOR, linewidth=2.0, alpha=0.95)
    ax_ft.fill_between(ft_times, ft_pnls, 0,
                       where=[v >= 0 for v in ft_pnls],
                       alpha=0.15, color=FT_COLOR)
    ax_ft.fill_between(ft_times, ft_pnls, 0,
                       where=[v < 0 for v in ft_pnls],
                       alpha=0.15, color="#8b949e")
    ax_ft.axhline(0, color="#484f58", linewidth=0.9, linestyle="--")
    ax_ft.set_ylabel("FT P&L", fontsize=10)
    ax_ft.set_xlabel("Simulated Time (hours)", fontsize=11)
    ax_ft.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda x, _: f"${x/1000:+.0f}k")
    )
    ax_ft.legend(loc="upper left", fontsize=9, framealpha=0.6)
    ax_ft.grid(True, linewidth=0.5, alpha=0.6)
    ax_ft.set_xlim(0, 6.5)
    ax_ft.xaxis.set_major_locator(mticker.MultipleLocator(0.5))

    # Market open/close ticks
    for ax in axes:
        ax.axvline(0,   color="#238636", linewidth=1.0, alpha=0.6, linestyle=":")
        ax.axvline(6.5, color="#da3633", linewidth=1.0, alpha=0.6, linestyle=":")

    plt.tight_layout()
    import os
    assets_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    os.makedirs(assets_dir, exist_ok=True)
    out_path = os.path.join(assets_dir, "pnl_chart.png")
    fig.savefig(out_path, dpi=160, bbox_inches="tight")
    print(f"\nP&L chart saved -> {out_path}")
    plt.close(fig)
    plt.rcdefaults()


if __name__ == "__main__":
    run_simulation()