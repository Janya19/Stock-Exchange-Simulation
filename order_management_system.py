from typing import Dict
from stock_exchange import StockExchange
from order_book import Order, OrderType


class OMS:
    """  Order Management System:- Manages trader cash, portfolio and sends orders to the exchange. """


    def __init__(self, trader_id: str, exchanges: Dict[str, StockExchange], initial_cash: float = 0):

        self.trader_id = trader_id

        # dictionary of exchanges
        # Example: {"EX1": exchange1, "EX2": exchange2}
        self.exchanges = exchanges

        # trader cash balance
        self.cash = initial_cash

        # portfolio: stock -> quantity
        self.portfolio: Dict[str, int] = {}

    # Cash Management

    def deposit_cash(self, amount: float):         # adds money to traders account.

        if amount <= 0:
            raise ValueError("Deposit must be positive")

        self.cash += amount

    def withdraw_cash(self, amount: float):      # removes money from trader's account

        if amount > self.cash:
            raise ValueError("Not enough cash")

        self.cash -= amount

    def get_cash(self):         # returns current trader cash

        return self.cash


    # Portfolio Value

    def get_portfolio_value(self):   # computes cash + value of all stocks using mark-to-market pricing

        total_value = self.cash

        for stock, quantity in self.portfolio.items():
            # use last traded price from any exchange for mark-to-market valuation
            for exchange in self.exchanges.values():
                price = exchange.get_last_traded_price(stock)

                if price is not None:
                    total_value += quantity * price
                    break

        return total_value


    # Place Buy Order
    # First check cash, then create order object, send order to exchange and then process trade.

    def place_buy_order(self, exchange_name: str, stock: str, price: float, quantity: int = 1000):

        exchange = self.exchanges.get(exchange_name)

        if exchange is None:
            print("Exchange not found")
            return

        cost = price * quantity

        if cost > self.cash:
            print("Not enough cash to place buy order")
            return

        order = Order(
            trader_id=self.trader_id,
            stock=stock,
            order_type=OrderType.BUY,
            price=price,
            quantity=quantity
        )

        trades = exchange.place_order(order)

        self._process_trades(trades)

    # Place Sell Order

    def place_sell_order(self, exchange_name: str, stock: str, price: float, quantity: int = 1000):

        exchange = self.exchanges.get(exchange_name)

        if exchange is None:
            print("Exchange not found")
            return

        if self.portfolio.get(stock, 0) < quantity:
            print("Not enough shares to sell")
            return

        order = Order(
            trader_id=self.trader_id,
            stock=stock,
            order_type=OrderType.SELL,
            price=price,
            quantity=quantity
        )

        trades = exchange.place_order(order)

        self._process_trades(trades)


    # Process Trade Results

    def _process_trades(self, trades):


        for buyer, seller, stock, price, quantity in trades:

            # if this trader bought shares

            if buyer == self.trader_id:
                # update portfolio
                self.portfolio[stock] = self.portfolio.get(stock, 0) + quantity
                # deduct cash
                self.cash -= price * quantity

            # if this trader sold shares

            if seller == self.trader_id:
                # reduce shares
                self.portfolio[stock] = self.portfolio.get(stock, 0) - quantity
                # add cash
                self.cash += price * quantity