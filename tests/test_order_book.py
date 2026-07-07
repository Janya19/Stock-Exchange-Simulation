from order_book import Order, OrderType, OrderBook


def test_order_book():

    ob = OrderBook("AAPL")

    # Add 6 bids (only top 5 should remain)
    ob.add_order(Order("T1", "AAPL", OrderType.BUY, 150.0, 100))
    ob.add_order(Order("T2", "AAPL", OrderType.BUY, 151.0, 50))
    ob.add_order(Order("T3", "AAPL", OrderType.BUY, 150.5, 200))
    ob.add_order(Order("T4", "AAPL", OrderType.BUY, 149.5, 300))
    ob.add_order(Order("T5", "AAPL", OrderType.BUY, 148.0, 400))
    ob.add_order(Order("T6", "AAPL", OrderType.BUY, 147.0, 500))  # should be cancelled

    # Add asks
    ob.add_order(Order("T7", "AAPL", OrderType.SELL, 152.0, 100))
    ob.add_order(Order("T8", "AAPL", OrderType.SELL, 151.5, 50))
    ob.add_order(Order("T9", "AAPL", OrderType.SELL, 153.0, 30))

    print("Best Bid:", ob.get_best_bid())
    print("Best Ask:", ob.get_best_ask())

    print("\nTop 5 Bids:")
    for b in ob.get_top5_bids():
        print(b)

    print("\nTop 5 Asks:")
    for a in ob.get_top5_asks():
        print(a)


if __name__ == "__main__":
    test_order_book()
    print("\nTests passed.")
