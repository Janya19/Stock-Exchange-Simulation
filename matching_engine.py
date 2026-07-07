from typing import List, Tuple
from order_book import OrderBook, Order


class MatchingEngine:
    """ Matches buy and sell orders in an OrderBook using price-time priority """

    def match(self, order_book: OrderBook) -> List[Tuple[str, str, str, float, int]]:

        trades = []  # we create an empty list to store all the trades.

        while True:
            best_bid = order_book.get_best_bid()
            best_ask = order_book.get_best_ask()

            # No orders available
            if best_bid is None or best_ask is None:
                break

            # Check if trade can occur
            if best_bid.price < best_ask.price:
                break

            # Determine trade quantity
            trade_quantity = min(best_bid.quantity, best_ask.quantity)

            # Trade price
            trade_price = best_ask.price

            # Record the trade
            trades.append(
                (
                    best_bid.trader_id,
                    best_ask.trader_id,
                    best_bid.stock,
                    trade_price,
                    trade_quantity
                )
            )

            # Reduce quantities
            best_bid.quantity -= trade_quantity
            best_ask.quantity -= trade_quantity

            # Remove completed orders
            if best_bid.quantity == 0:
                order_book.bids.pop(0)

            if best_ask.quantity == 0:
                order_book.asks.pop(0)

        return trades
