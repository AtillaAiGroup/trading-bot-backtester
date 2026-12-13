"""Example: paper-trading simulator with dry-run alerts (nothing is sent)."""
from trading_bot_backtester import synthetic_ohlcv
from trading_bot_backtester.alerts import WebhookAlert
from trading_bot_backtester.paper import PaperTrader, SimulatedFeed
from trading_bot_backtester.strategies import SmaCrossover

alert = WebhookAlert()  # dry-run by default
trader = PaperTrader(SmaCrossover(), alert=alert)
equity = trader.run(SimulatedFeed(synthetic_ohlcv(n=750, seed=42)))
print(f"fills={len(trader.fills)} final={equity[-1]:,.2f} alerts_recorded={len(alert.sent)}")
