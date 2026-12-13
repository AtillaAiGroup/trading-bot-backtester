"""Example: train Q-learning agent on first 70%, test out-of-sample."""
from trading_bot_backtester import Backtester, QLearningAgent, RlStrategy, synthetic_ohlcv

bars = synthetic_ohlcv(n=750, seed=42)
split = int(len(bars) * 0.7)
agent = QLearningAgent()
agent.train(bars[:split], episodes=30, seed=42)
print(Backtester().run(bars[split:], RlStrategy(agent)).performance.as_row())
