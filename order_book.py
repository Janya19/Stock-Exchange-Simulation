import time
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Optional


class OrderType(Enum):
    BUY = "BUY"
    SELL = "SELL"


@dataclass
class Order:
    """
    Represents a single order in the market.
    """
    trader_id: str
    stock: str
    order_type: OrderType
    price: float
    quantity: int
    timestamp: float = field(default_factory=time.time)

    def __str__(self):
        return f"Order({self.order_type.name} {self.quantity} {self.stock} @ {self.price:.2f}, trader={self.trader_id})"


class OrderBook:
    """
    Maintains the bids and asks for a single stock.
    Bids are ordered by highest price and earliest timestamp.
    Asks are ordered by lowest price and earliest timestamp.
    """

    def __init__(self, stock: str):
        self.stock = stock
        self.bids: List[Order] = []  # Buy orders
        self.asks: List[Order] = []  # Sell orders

    def add_order(self, order: Order):
        if order.stock != self.stock:
            raise ValueError(
                f"Order stock {order.stock} does not match OrderBook stock {self.stock}"
            )

        if order.order_type == OrderType.BUY:
            self.bids.append(order)

            # price-time priority
            self.bids.sort(key=lambda x: (-x.price, x.timestamp))

            # keep only top 5 bids
            if len(self.bids) > 5:
                cancelled = self.bids.pop()
                print(f"Order cancelled (not in top 5 bids): {cancelled}")

        elif order.order_type == OrderType.SELL:
            self.asks.append(order)

            # price-time priority
            self.asks.sort(key=lambda x: (x.price, x.timestamp))

            # keep only top 5 asks
            if len(self.asks) > 5:
                cancelled = self.asks.pop()
                print(f"Order cancelled (not in top 5 asks): {cancelled}")

    def get_best_bid(self) -> Optional[Order]:
        """
        Returns the best bid order (highest price).
        """
        return self.bids[0] if self.bids else None

    def get_best_ask(self) -> Optional[Order]:
        """
        Returns the best ask order (lowest price).
        """
        return self.asks[0] if self.asks else None

    def get_top5_bids(self) -> List[Order]:
        """
        Returns the top 5 bids.
        """
        return self.bids[:5]

    def get_top5_asks(self) -> List[Order]:
        """
        Returns the top 5 asks.
        """
        return self.asks[:5]

    def __str__(self):
        return f"OrderBook({self.stock}) | Bids: {len(self.bids)}, Asks: {len(self.asks)}"
