# Stock Exchange Simulation

This repository contains our team's implementation of the discrete-event market simulation programming assignment for the JPMorgan Chase Quant Finance Mentorship Program (QFMP) 2026.

The project models a 6.5-hour trading day across two independent exchanges, simulating how stock prices propagate, how limit order books match buyers and sellers, and how algorithmic traders can capture arbitrage opportunities.

---

## What Does This Project Do?

At its core, this project simulates a simplified version of modern equity markets. It lets us observe how automated trading strategies, random retail order flows, and market-making strategies interact to drive stock prices and portfolio valuations.

Here is a breakdown of the key concepts modeled in this system:

### 1. The Limit Order Book (LOB)
Stock exchanges do not set prices; they match buyers and sellers using an **Order Book**. 
* **Bids (Buy Orders):** Buyers state the maximum price they are willing to pay and the number of shares they want.
* **Asks (Sell Orders):** Sellers state the minimum price they are willing to accept and the number of shares they want to sell.
* **Price-Time Priority:** Orders are matched based on who has the best price. If two orders have the same price, the one placed first gets filled first.
* **Top-5 Level Limit:** To simulate realistic exchange memory limits and data feeds, our exchanges only keep track of the best 5 bid prices and best 5 ask prices. Any order pushed outside the top 5 levels is automatically cancelled.

### 2. Cross-Exchange Arbitrage
Because the two stock exchanges (EX1 and EX2) operate independently, price discrepancies can naturally arise. For instance, a stock might be trading for $100.00 on EX1 but $100.50 on EX2.
* **Arbitrage** is the practice of exploiting these discrepancies by buying a security in one market and simultaneously selling it in another at a higher price.
* In our simulation, the **Fast Trader** acts at sub-second ticks to spot these mispricings. If it finds a case where `EX1 Ask < EX2 Bid`, it buys on EX1 and sells on EX2 in the same instant, securing a risk-free profit of $0.50 per share.

### 3. Simulation Workflow & Participants
The simulation runs for **23,400 seconds (6.5 hours)** using 0.5-second time steps (46,800 ticks total).
* **The Market Maker (MM):** Simulates liquidity by continuously posting bid and ask spreads on both exchanges for all five stocks (`AAPL`, `MSFT`, `GOOGL`, `AMZN`, `TSLA`). The prices follow a random walk around a slowly drifting mid-price.
* **5 Regular Traders (T1-T5):** Act on every integer second. They randomly buy or sell 1000 shares to simulate general market order flow, choosing their execution exchange based on which book has less matching liquidity at their target price.
* **The Fast Trader (FT):** Scans the books on every half-second tick (0.5s, 1.5s, ...) to execute arbitrage trades, correcting cross-exchange price anomalies.

---

## Platform Architecture

The project is structured in a modular, event-driven layout:

```mermaid
graph TD
    classDef main fill:#58a6ff,stroke:#30363d,color:#0d1117,font-weight:bold;
    classDef component fill:#1f6feb,stroke:#30363d,color:#ffffff;
    classDef engine fill:#238636,stroke:#30363d,color:#ffffff;

    subgraph Simulation orchestrator [Simulation Orchestrator]
        MM["Market Maker (MM)"]
        T["Traders (T1 - T5)"]
        FT["Fast Trader (FT)"]
    end

    subgraph Participant_OMS [Order Management Systems]
        OMS_T["Trader OMS"]
        OMS_FT["Fast Trader OMS"]
    end

    subgraph Exchanges [Stock Exchanges]
        EX1["Stock Exchange (EX1)"]:::main
        EX2["Stock Exchange (EX2)"]:::main
    end

    subgraph Inside_Exchange [Exchange Components]
        OB["Order Book"]:::component
        ME["Matching Engine"]:::engine
    end

    %% Wiring
    T -->|uses| OMS_T
    FT -->|uses| OMS_FT
    
    OMS_T -->|places orders| EX1
    OMS_T -->|places orders| EX2
    OMS_FT -->|places orders| EX1
    OMS_FT -->|places orders| EX2
    
    MM -->|reposts quotes| EX1
    MM -->|reposts quotes| EX2

    EX1 -->|manages| OB
    EX1 -->|runs| ME
```

* **`stock_exchange.py` / `matching_engine.py`:** Hosts the exchanges and evaluates when crossing orders should execute.
* **`order_management_system.py`:** Represents each participant's broker account. It tracks cash balances, stock holdings, and performs mark-to-market valuations (valuing stock holdings using the latest traded market price).
* **`trader.py` / `fast_trader.py`:** Implements the trading logic and decision rules for the participants.
* **`simulation.py`:** The coordinator that runs the tick loop, manages time, and plots the results.

---

## Design & Implementation Highlights

Our implementation includes several robust features to ensure trading accuracy and simulation performance:

1. **Double-Sided Matching Settlement:** When an order is matched by the exchange, both the buyer and seller OMS accounts are updated simultaneously. This ensures that resting order makers receive cash/stock immediately upon execution.
2. **Arbitrage Leg Protection:** The Fast Trader verifies cash and share balances on its OMS before initiating an arbitrage cycle. If it lacks the funds or shares to complete both sides of the trade, it will not place the orders. This prevents one-legged execution failures and directional risk.
3. **Accurate Wealth-Based P&L:** P&L tracking isolates trading gains from cash top-ups. Since regular traders deposit cash from their off-exchange bank accounts when trading cash gets low, we subtract these bank deposits from their final portfolio values to compute true net trading profits.
4. **High-Speed Event Loop:** The simulation loop redirects standard output logging during execution. This reduces terminal IO overhead, allowing the full 6.5-hour trading day simulation to execute in under 20 seconds.

---

## Directory Layout
```
├── README.md               # Project overview and documentation
├── conftest.py             # Pytest configuration
├── .gitignore              # Git ignore file
├── fast_trader.py          # Arbitrage Fast Trader implementation
├── trader.py               # Standard Trader implementation
├── order_management_system.py # Portfolio, cash, and MTM valuations
├── order_book.py           # Order Book (Price-time priority & Top-5 levels)
├── matching_engine.py      # Matching and transaction settlement
├── stock_exchange.py       # Stock Exchange logic
├── simulation.py           # Simulation engine and Market Maker
├── assets/
│   └── pnl_chart.png       # Generated P&L curves over time
├── docs/
│   └── Programming_Assignment_JPMQMP26.pdf # Specification document
└── tests/                  # Automated unit test suite
    ├── test_fast_trader.py
    ├── test_order_book.py
    ├── test_stock_exchange.py
    ├── trader_test.py
    ├── matching_engine_testing.py
    └── oms_test.py
```

---

## Getting Started

### Prerequisites
Make sure you have Python 3.10+ installed. Install the required visualizer and test dependencies:
```bash
pip install matplotlib pytest
```

### Running Tests
To run the automated verification test suite:
```bash
pytest
```

### Running the Simulation
To run the full 6.5-hour trading day simulation:
```bash
python simulation.py
```

At completion, the final P&L table will print to the console, and the visualization chart will save to `assets/pnl_chart.png`.

---

## Results & Visualizations

### Final Net P&L Summary
Values are tracked in USD, showing the final state after the 6.5-hour run:

| Trader | Start Value | End Value | Net P&L |
| :--- | :--- | :--- | :--- |
| **T1** | 5,610,000.00 | 7,570,362.15 | **+1,960,362.15** |
| **T2** | 5,610,000.00 | 9,048,816.96 | **+3,438,816.96** |
| **T3** | 5,610,000.00 | 10,330,205.40 | **+4,720,205.40** |
| **T4** | 5,610,000.00 | 9,567,704.63 | **+3,957,704.63** |
| **T5** | 5,610,000.00 | 10,531,902.41 | **+4,921,902.41** |
| **FT** (Arbitrage) | 6,220,000.00 | 6,271,696.18 | **+51,696.18** |

### P&L Plot
The generated chart is saved to `assets/pnl_chart.png` at the end of the simulation:

![P&L Curve](assets/pnl_chart.png)
