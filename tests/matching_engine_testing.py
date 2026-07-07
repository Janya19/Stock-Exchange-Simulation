from order_book import OrderBook, Order, OrderType
from matching_engine import MatchingEngine


def test_matching_engine():

    orderbook = OrderBook("AAPL")

    # Add buy order
    orderbook.add_order(
        Order("T1", "AAPL", OrderType.BUY, 150, 1000)
    )

    # Add sell order
    orderbook.add_order(
        Order("T2", "AAPL", OrderType.SELL, 149, 1000)
    )

    engine = MatchingEngine()

    trades = engine.match(orderbook)

    print("Trades executed:\n")

    for buyer, seller, stock, price, quantity in trades:
        print(
            f"Buyer: {buyer}, Seller: {seller}, "
            f"Stock: {stock}, Price: {price}, Quantity: {quantity}"
        )


if __name__ == "__main__":
    test_matching_engine()
    print("\nMatching Engine Test Completed.")
