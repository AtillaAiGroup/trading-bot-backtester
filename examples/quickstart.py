"""Quickstart: compare all strategies on seeded synthetic data."""
from trading_bot_backtester import Backtester, buy_and_hold, synthetic_ohlcv, synthetic_pair
from trading_bot_backtester.strategies import default_strategies

bars = synthetic_ohlcv(n=750, seed=42)
_, bars_b = synthetic_pair(n=len(bars), seed=42)
bt = Backtester()
for result in [buy_and_hold(bars)] + [bt.run(bars, s) for s in default_strategies(bars_b)]:
    p = result.performance.as_row()
    print(f"{result.strategy:26s} ret {p['total_return_%']:8.2f}% sharpe {p['sharpe']:.3f} "
          f"maxDD {p['max_dd_%']:.2f}% trades {p['trades']}")
print("Synthetic data only — not a profit claim.")
