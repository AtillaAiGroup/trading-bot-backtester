"""Example: 60/40 two-asset portfolio with monthly rebalancing."""
from trading_bot_backtester import PortfolioBacktester, synthetic_ohlcv, synthetic_pair

a, b = synthetic_pair(n=750, seed=42)
result = PortfolioBacktester(rebalance_every=21).run({"A": a, "B": b}, {"A": 0.6, "B": 0.4})
print(result.performance.as_row(), "rebalances:", result.rebalances)
