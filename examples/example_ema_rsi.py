"""Example: ema_rsi strategy + HTML dashboard."""
from pathlib import Path
from trading_bot_backtester import Backtester, synthetic_ohlcv
from trading_bot_backtester.cli import STRATEGIES
from trading_bot_backtester.report import html_dashboard

result = Backtester().run(synthetic_ohlcv(n=750, seed=42), STRATEGIES["ema_rsi"]())
print(result.strategy, result.performance.as_row())
Path("dashboard_ema_rsi.html").write_text(html_dashboard(result), encoding="utf-8")
