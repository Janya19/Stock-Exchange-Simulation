import random
from order_management_system import OMS


class Trader:

    def __init__(self, trader_id, exchanges, initial_cash, stocks):

        self.trader_id = trader_id

        # create OMS
        self.oms = OMS(trader_id, exchanges, initial_cash)

        # list of stocks trader can trade
        self.stocks = stocks

        # bank account
        self.bank_account = initial_cash


    # Choose price according to rules

    def _choose_price(self, stock):

        exchanges = list(self.oms.exchanges.values())

        all_bids = [ex.get_best_bid(stock) for ex in exchanges if ex.get_best_bid(stock)]
        all_asks = [ex.get_best_ask(stock) for ex in exchanges if ex.get_best_ask(stock)]

        if not all_bids or not all_asks:
            last_prices = [ex.get_last_traded_price(stock) for ex in exchanges if ex.get_last_traded_price(stock)]
            last_price = last_prices[0] if last_prices else 100
            return last_price * random.uniform(0.95, 1.05)

        best_bid = max(all_bids, key=lambda o: o.price).price
        best_ask = min(all_asks, key=lambda o: o.price).price
        mid_price = (best_bid + best_ask) / 2

        return random.choice([best_bid, best_ask, mid_price])


    # Trader action

    def act(self):

        # loop over all stocks
        for stock in self.stocks:

            # choose buy or sell
            action = random.choice(["BUY", "SELL"])

            # choose exchange randomly
            price = self._choose_price(stock)

            quantity = 1000

            # Exchange selection based on assignment rules
            exchange1, exchange2 = list(self.oms.exchanges.keys())
            ex1 = self.oms.exchanges[exchange1]
            ex2 = self.oms.exchanges[exchange2]

            if action == "BUY":
                bid1 = ex1.get_best_bid(stock)
                bid2 = ex2.get_best_bid(stock)
                has1 = bid1 is not None and abs(bid1.price - price) < 0.0001
                has2 = bid2 is not None and abs(bid2.price - price) < 0.0001

                if has1 and not has2:
                    exchange_name = exchange2      # go to the other one
                elif has2 and not has1:
                    exchange_name = exchange1      # go to the other one
                else:
                    exchange_name = random.choice([exchange1, exchange2])  # both or neither

                print(f"{self.trader_id} BUY {stock} @ {price}")

                self.oms.place_buy_order(
                    exchange_name,
                    stock,
                    price,
                    quantity
                )

            else:  # SELL
                ask1 = ex1.get_best_ask(stock)
                ask2 = ex2.get_best_ask(stock)
                has1 = ask1 is not None and abs(ask1.price - price) < 0.0001
                has2 = ask2 is not None and abs(ask2.price - price) < 0.0001

                if has1 and not has2:
                    exchange_name = exchange2
                elif has2 and not has1:
                    exchange_name = exchange1
                else:
                    exchange_name = random.choice([exchange1, exchange2])

                print(f"{self.trader_id} SELL {stock} @ {price}")

                self.oms.place_sell_order(
                    exchange_name,
                    stock,
                    price,
                    quantity
                )

    # portfolio value

    def get_portfolio_value(self):

        return self.oms.get_portfolio_value()