from typing import Dict, List, Tuple, Optional
from order_book import OrderBook, Order
from matching_engine import MatchingEngine


class StockExchange:
    """ Represents a stock exchange that manages order books and a matching engine.
    """

    def __init__(self, name: str):
        self.name = name
        self.orderbooks: Dict[str, OrderBook] = {}   # stores all stocks
        self.engine = MatchingEngine() # connects the exchange to matching engine
        self.last_traded_price: Dict[str, float] = {}
        self.oms_registry = {}

    def place_order(self, order: Order) -> List[Tuple[str, str, float, int]]:
        """ This accept an order and attempt to match it.
        """

        stock = order.stock # get stock name

        if stock not in self.orderbooks:           # create orderbook if needed as this might be the first order for that stock
            self.orderbooks[stock] = OrderBook(stock)

        orderbook = self.orderbooks[stock]

        # Add order to book
        orderbook.add_order(order)

        # Run matching engine
        trades = self.engine.match(orderbook)

        # Update last traded price and notify resting traders
        for buyer, seller, stock, price, qty in trades:
            self.last_traded_price[stock] = price
            
            # Identify the resting trader
            resting_trader_id = seller if buyer == order.trader_id else buyer
            
            # Notify resting trader's OMS if registered
            if resting_trader_id in self.oms_registry:
                try:
                    self.oms_registry[resting_trader_id]._process_trades([(buyer, seller, stock, price, qty)])
                except Exception:
                    pass

        return trades

    def get_last_traded_price(self, stock: str) -> Optional[float]:

        return self.last_traded_price.get(stock)

    def get_best_bid(self, stock: str):

        if stock not in self.orderbooks:
            return None

        return self.orderbooks[stock].get_best_bid()

    def get_best_ask(self, stock: str):

        if stock not in self.orderbooks:
            return None

        return self.orderbooks[stock].get_best_ask()

    def get_top5_orders(self, stock: str):

        if stock not in self.orderbooks:
            return None

        orderbook = self.orderbooks[stock]

        return {
            "bids": orderbook.get_top5_bids(),
            "asks": orderbook.get_top5_asks()
        }