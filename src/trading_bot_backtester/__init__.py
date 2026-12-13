"""Trading Bot Backtester by AtillAI — research/backtesting only.

No live trading, no broker connection, no profit promises.
"""
from .data import Bar, load_csv, synthetic_ohlcv, synthetic_pair
from .engine import Backtester, BacktestResult, CostConfig, buy_and_hold
from .metrics import Performance, evaluate
from .portfolio import PortfolioBacktester
from .risk import RiskConfig
from .rl_agent import QLearningAgent, RlStrategy
from .strategies import default_strategies

__version__ = "0.1.0"
__all__ = ["Bar", "load_csv", "synthetic_ohlcv", "synthetic_pair", "Backtester",
           "BacktestResult", "CostConfig", "buy_and_hold", "Performance", "evaluate",
           "PortfolioBacktester", "RiskConfig", "QLearningAgent", "RlStrategy",
           "default_strategies", "__version__"]
