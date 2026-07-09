from stock_exchange import StockExchange
from trader import Trader
from order_book import Order, OrderType


def test_trader():

    # create exchanges
    exchange1 = StockExchange("EX1")
    exchange2 = StockExchange("EX2")

    exchanges = {
        "EX1": exchange1,
        "EX2": exchange2
    }

    # create stock list
    stocks = ["AAPL"]

    # add some initial orders so bid/ask exist
    exchange1.place_order(Order("T0", "AAPL", OrderType.BUY, 100, 1000))
    exchange1.place_order(Order("T0", "AAPL", OrderType.SELL, 102, 1000))

    exchange2.place_order(Order("T0", "AAPL", OrderType.BUY, 99, 1000))
    exchange2.place_order(Order("T0", "AAPL", OrderType.SELL, 103, 1000))

    # create trader
    trader = Trader("T1", exchanges, 100000, stocks)

    # simulate few actions
    for i in range(5):
        print("\nStep:", i)
        trader.act()

    print("\nTrader Cash:", trader.oms.get_cash())
    print("Trader Portfolio:", trader.oms.portfolio)
    print("Portfolio Value:", trader.get_portfolio_value())


if __name__ == "__main__":
    test_trader()
    print("\nTrader test completed.")