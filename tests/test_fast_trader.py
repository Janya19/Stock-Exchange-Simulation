from stock_exchange import StockExchange
from order_book import Order, OrderType
from fast_trader import FastTrader


def setup_exchanges():
    ex1 = StockExchange("EX1")
    ex2 = StockExchange("EX2")
    return ex1, ex2


def print_market(ex1, ex2, stock):
    print(f"\n{stock} MARKET")
    print("EX1 Bid:", ex1.get_best_bid(stock))
    print("EX1 Ask:", ex1.get_best_ask(stock))
    print("EX2 Bid:", ex2.get_best_bid(stock))
    print("EX2 Ask:", ex2.get_best_ask(stock))


def print_trader_state(ft):
    print("\nTrader State")
    print("Cash:", ft.oms.get_cash())
    print("Portfolio:", ft.oms.portfolio)
    print("Portfolio Value:", ft.get_portfolio_value())


# ------------------------------------------------
# TEST 1: Arbitrage EX1 → EX2
# ------------------------------------------------
def test_arbitrage_ex1_to_ex2():

    print("\n==============================")
    print("TEST 1: Buy EX1, Sell EX2")
    print("==============================")

    ex1, ex2 = setup_exchanges()
    exchanges = {"EX1": ex1, "EX2": ex2}

    # EX1 cheaper
    ex1.place_order(Order("T0", "AAPL", OrderType.SELL, 100, 1000))
    ex1.place_order(Order("T0", "AAPL", OrderType.BUY,  99, 1000))

    # EX2 higher bid
    ex2.place_order(Order("T0", "AAPL", OrderType.BUY, 105, 1000))
    ex2.place_order(Order("T0", "AAPL", OrderType.SELL,110, 1000))

    ft = FastTrader(
        "FT1",
        exchanges,
        initial_cash=200000,
        stocks=["AAPL"],
        initial_portfolio={"AAPL":5000}
    )

    print_market(ex1, ex2, "AAPL")

    cash_before = ft.oms.get_cash()

    ft.act()

    cash_after = ft.oms.get_cash()

    profit = cash_after - cash_before

    print_trader_state(ft)

    print("\nExpected Profit:", (105 - 100) * 1000)
    print("Actual Profit:", profit)

    assert abs(profit - 5000) < 1e-6

    print("PASSED")


# ------------------------------------------------
# TEST 2: Arbitrage EX2 → EX1
# ------------------------------------------------
def test_arbitrage_ex2_to_ex1():

    print("\n==============================")
    print("TEST 2: Buy EX2, Sell EX1")
    print("==============================")

    ex1, ex2 = setup_exchanges()
    exchanges = {"EX1": ex1, "EX2": ex2}

    ex1.place_order(Order("T0", "AAPL", OrderType.BUY, 108, 1000))
    ex1.place_order(Order("T0", "AAPL", OrderType.SELL,115,1000))

    ex2.place_order(Order("T0", "AAPL", OrderType.SELL,103,1000))
    ex2.place_order(Order("T0", "AAPL", OrderType.BUY,100,1000))

    ft = FastTrader(
        "FT1",
        exchanges,
        initial_cash=200000,
        stocks=["AAPL"],
        initial_portfolio={"AAPL":5000}
    )

    print_market(ex1, ex2, "AAPL")

    cash_before = ft.oms.get_cash()

    ft.act()

    cash_after = ft.oms.get_cash()

    profit = cash_after - cash_before

    print_trader_state(ft)

    print("\nExpected Profit:", (108 - 103) * 1000)
    print("Actual Profit:", profit)

    assert abs(profit - 5000) < 1e-6

    print("PASSED")


# ------------------------------------------------
# TEST 3: No Arbitrage
# ------------------------------------------------
def test_no_arbitrage():

    print("\n==============================")
    print("TEST 3: No Arbitrage")
    print("==============================")

    ex1, ex2 = setup_exchanges()
    exchanges = {"EX1": ex1, "EX2": ex2}

    ex1.place_order(Order("T0", "AAPL", OrderType.BUY, 100,1000))
    ex1.place_order(Order("T0", "AAPL", OrderType.SELL,105,1000))

    ex2.place_order(Order("T0", "AAPL", OrderType.BUY, 99,1000))
    ex2.place_order(Order("T0", "AAPL", OrderType.SELL,104,1000))

    ft = FastTrader(
        "FT1",
        exchanges,
        initial_cash=200000,
        stocks=["AAPL"],
        initial_portfolio={"AAPL":5000}
    )

    cash_before = ft.oms.get_cash()

    ft.act()

    cash_after = ft.oms.get_cash()

    print_trader_state(ft)

    assert abs(cash_before - cash_after) < 1e-6

    print("PASSED")


# ------------------------------------------------
# TEST 4: Insufficient Quantity
# ------------------------------------------------
def test_insufficient_quantity():

    print("\n==============================")
    print("TEST 4: Insufficient Quantity")
    print("==============================")

    ex1, ex2 = setup_exchanges()
    exchanges = {"EX1": ex1, "EX2": ex2}

    ex1.place_order(Order("T0", "AAPL", OrderType.SELL,100,500))  # not enough
    ex1.place_order(Order("T0", "AAPL", OrderType.BUY,99,1000))

    ex2.place_order(Order("T0", "AAPL", OrderType.BUY,106,1000))
    ex2.place_order(Order("T0", "AAPL", OrderType.SELL,110,1000))

    ft = FastTrader(
        "FT1",
        exchanges,
        initial_cash=200000,
        stocks=["AAPL"],
        initial_portfolio={"AAPL":5000}
    )

    cash_before = ft.oms.get_cash()

    ft.act()

    cash_after = ft.oms.get_cash()

    print_trader_state(ft)

    assert abs(cash_before - cash_after) < 1e-6

    print("PASSED")


# ------------------------------------------------
# RUN ALL TESTS
# ------------------------------------------------
if __name__ == "__main__":

    test_arbitrage_ex1_to_ex2()
    test_arbitrage_ex2_to_ex1()
    test_no_arbitrage()
    test_insufficient_quantity()

    print("\n==============================")
    print("ALL TESTS PASSED")
    print("==============================")