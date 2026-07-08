from stock_exchange import StockExchange
from order_management_system import OMS
from order_book import Order, OrderType

# create exchanges
exchange1 = StockExchange("EX1")
exchange2 = StockExchange("EX2")

exchanges = {
    "EX1": exchange1,
    "EX2": exchange2
}

# create OMS for trader
oms = OMS("T1", exchanges, 100000)

# create a seller first so trade can happen
exchange1.place_order(Order("T0", "AAPL", OrderType.SELL, 150, 600))

# now place buy order for 600 shares (costs $90,000)
oms.place_buy_order("EX1", "AAPL", 150, 600)

print("Cash:", oms.get_cash())
print("Portfolio:", oms.portfolio)
print("Portfolio Value:", oms.get_portfolio_value())
print("Portfolio Value:", oms.get_portfolio_value())