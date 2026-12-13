# Architecture

```
data.py        Bar, seeded synthetic OHLCV (GBM + regimes), CSV loader
indicators.py  SMA/EMA/RSI/MACD/Bollinger/Donchian channels/z-score (None in warm-up)
strategies.py  7 strategies -> target exposure signal per bar, past data only
engine.py      event-driven backtester: signal[i-1] fills at open[i],
               intrabar stop/target, costs on every fill, kill-switch
risk.py        position sizing (fraction + risk-per-trade), drawdown kill-switch
metrics.py     Sharpe/Sortino/Calmar/max-DD/win-rate/profit-factor
portfolio.py   multi-asset weights + periodic rebalancing with costs
rl_agent.py    tabular Q-learning (RSI x trend x momentum x position = 54 states)
paper.py       paper-trading simulator: Feed protocol, SimulatedFeed, fills book
alerts.py      Telegram/webhook hooks, DRY-RUN by default, env-only credentials
config.py      JSON/TOML config -> Backtester
report.py      ASCII curve, equity CSV, self-contained HTML dashboard (inline SVG)
cli.py         atillai-tradebot run|compare|paper|sweep|walk-forward|rl
```

Design rules: zero dependencies; no look-ahead (tested); every fill pays
commission + slippage + half-spread; synthetic data is a fixture, never
evidence; no broker/live-order code exists in this repo by design.
