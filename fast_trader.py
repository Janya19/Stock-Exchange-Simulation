from order_management_system import OMS
class FastTrader:
    def __init__(self, trader_id, exchanges, initial_cash, stocks, initial_portfolio=None):

        self.trader_id = trader_id
        self.oms = OMS(trader_id, exchanges, initial_cash)
        self.stocks = stocks

        # seed portfolio
        if initial_portfolio:
            self.oms.portfolio = initial_portfolio.copy()

    def act(self):
        # get the two exchanges
        exchange_names = list(self.oms.exchanges.keys())
        ex1 = self.oms.exchanges[exchange_names[0]]
        ex2 = self.oms.exchanges[exchange_names[1]]

        ex1_name = exchange_names[0]
        ex2_name = exchange_names[1]

        quantity = 1000

        # check each stock
        for stock in self.stocks:

            bid1 = ex1.get_best_bid(stock)
            ask1 = ex1.get_best_ask(stock)

            bid2 = ex2.get_best_bid(stock)
            ask2 = ex2.get_best_ask(stock)

            # skip if any price missing
            if bid1 is None or ask1 is None or bid2 is None or ask2 is None:
                continue

            # Case 1: Buy on EX1, Sell on EX2
            if ask1.price < bid2.price:

                if (ask1.quantity >= quantity and 
                    bid2.quantity >= quantity and 
                    self.oms.get_cash() >= ask1.price * quantity and 
                    self.oms.portfolio.get(stock, 0) >= quantity):
                    buy_price = ask1.price
                    sell_price = bid2.price

                    print(f"{self.trader_id} ARBITRAGE {stock}")
                    print(f"BUY  {stock} on {ex1_name} @ {buy_price}")
                    print(f"SELL {stock} on {ex2_name} @ {sell_price}")

                    self.oms.place_buy_order(
                        ex1_name,
                        stock,
                        buy_price,
                        quantity
                    )

                    self.oms.place_sell_order(
                        ex2_name,
                        stock,
                        sell_price,
                        quantity
                    )

                    continue

            # Case 2: Buy on EX2, Sell on EX1
            elif ask2.price < bid1.price:

                if (ask2.quantity >= quantity and 
                    bid1.quantity >= quantity and 
                    self.oms.get_cash() >= ask2.price * quantity and 
                    self.oms.portfolio.get(stock, 0) >= quantity):
                    buy_price = ask2.price
                    sell_price = bid1.price

                    print(f"{self.trader_id} ARBITRAGE {stock}")
                    print(f"BUY  {stock} on {ex2_name} @ {buy_price}")
                    print(f"SELL {stock} on {ex1_name} @ {sell_price}")

                    self.oms.place_buy_order(
                        ex2_name,
                        stock,
                        buy_price,
                        quantity
                    )

                    self.oms.place_sell_order(
                        ex1_name,
                        stock,
                        sell_price,
                        quantity
                    )

                    continue

    def get_portfolio_value(self):
        return self.oms.get_portfolio_value()