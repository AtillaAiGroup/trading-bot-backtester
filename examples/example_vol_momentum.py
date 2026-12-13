"""Example: vol_momentum strategy + HTML dashboard."""
from pathlib import Path
from trading_bot_backtester import Backtester, synthetic_ohlcv
from trading_bot_backtester.cli import STRATEGIES
from trading_bot_backtester.report import html_dashboard

result = Backtester().run(synthetic_ohlcv(n=750, seed=42), STRATEGIES["vol_momentum"]())
print(result.strategy, result.performance.as_row())
Path("dashboard_vol_momentum.html").write_text(html_dashboard(result), encoding="utf-8")
