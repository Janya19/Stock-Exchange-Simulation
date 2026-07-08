from stock_exchange import StockExchange
from order_book import Order, OrderType


def test_stock_exchange():

    exchange = StockExchange("NYSE")

    # Add some buy orders
    exchange.place_order(Order("T1", "AAPL", OrderType.BUY, 150.0, 1000))
    exchange.place_order(Order("T2", "AAPL", OrderType.BUY, 151.0, 1000))

    # Add sell orders
    exchange.place_order(Order("T3", "AAPL", OrderType.SELL, 152.0, 1000))
    exchange.place_order(Order("T4", "AAPL", OrderType.SELL, 149.0, 1000))

    # After this, trade should occur
    last_price = exchange.get_last_traded_price("AAPL")

    print("Last traded price:", last_price)

    best_bid = exchange.get_best_bid("AAPL")
    best_ask = exchange.get_best_ask("AAPL")

    print("Best Bid:", best_bid)
    print("Best Ask:", best_ask)

    top_orders = exchange.get_top5_orders("AAPL")

    print("\nTop 5 Bids:")
    for bid in top_orders["bids"]:
        print(bid)

    print("\nTop 5 Asks:")
    for ask in top_orders["asks"]:
        print(ask)


if __name__ == "__main__":
    test_stock_exchange()
    print("StockExchange test completed.")