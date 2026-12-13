# Trading Bot Backtester 🤖📈

**Event-driven backtesting engine with 7 strategies from scratch, a
Q-learning RL agent, risk management, realistic costs, walk-forward
validation, multi-asset portfolios and a paper-trading simulator —
zero dependencies, pure Python.**

> ⚠️ **Disclaimer: research and backtesting only.** No live trading, no
> broker connection, **no profit promises**. Past or synthetic
> performance does not predict future results. Trading involves risk of
> loss; nothing here is financial advice.

خلاصه فارسی: موتور بک‌تست رویدادمحور ربات ترید با ۷ استراتژی، ایجنت
یادگیری تقویتی، مدیریت ریسک و هزینه‌های واقعی، اعتبارسنجی walk-forward،
پورتفوی چنددارایی و شبیه‌ساز معاملات کاغذی؛ فقط برای پژوهش و آموزش،
بدون هیچ وعده سودی. نتایج زیر روی داده مصنوعی با بذر ثابت اندازه‌گیری
شده‌اند.

## Quickstart

```bash
pip install .            # or: PYTHONPATH=src python -m trading_bot_backtester
atillai-tradebot compare
atillai-tradebot run --strategy donchian --html dashboard.html
atillai-tradebot --csv your_ohlcv.csv run --strategy macd
atillai-tradebot rl              # train Q-learning, test out-of-sample
atillai-tradebot paper           # paper-trading simulator (dry-run alerts)
atillai-tradebot walk-forward
atillai-tradebot sweep           # with overfitting warning
```

## Measured results (seeded synthetic data, seed 42, 750 bars)

The synthetic GBM-with-regimes series **fell** over this window, so
buy-and-hold lost 26.35%. Every strategy also lost money after costs —
they mainly lost *less*, with far smaller drawdowns. That is the honest
measured table; we do not cherry-pick a seed that flatters the bots.

| Strategy | Return % | Sharpe | Max DD % | Trades |
|---|---:|---:|---:|---:|
| buy_and_hold | -26.35 | -0.181 | -57.84 | 0 |
| sma_crossover | -1.65 | -0.087 | -11.30 | 10 |
| ema_rsi_mean_reversion | 0.00 | 0.000 | 0.00 | 0 |
| macd | -12.18 | -0.752 | -16.75 | 33 |
| bollinger_breakout | -8.42 | -0.767 | -12.82 | 14 |
| donchian_turtle | -8.44 | -0.643 | -15.51 | 15 |
| vol_target_momentum | -8.78 | -1.054 | -11.74 | 32 |
| pairs_zscore | -4.38 | -0.356 | -11.60 | 21 |

Costs included: 0.10% commission + 0.05% slippage + half of 0.04%
spread per fill; 8% stop-loss; 25% drawdown kill-switch.
EMA+RSI never triggered on this series (no oversold dip above the
trend EMA) — reported as-is.

**Q-learning agent** (trained 30 episodes on first 70%, greedy
out-of-sample on last 30%, synthetic): return **-0.43%**, Sharpe
-0.162, max DD -1.75%, 15 trades, win rate 46.7%. A teaching baseline,
not an edge.

**Walk-forward** (SMA crossover, 4 folds): fold returns -2.46%,
-3.50%, +2.21%, +1.76% — mixed, as honest out-of-sample results are.

## Features

- **Engine**: no look-ahead (signal fills next bar open; tested),
  intrabar stop-loss/take-profit, shorting optional, kill-switch.
- **Strategies**: SMA crossover, EMA+RSI mean reversion, MACD,
  Bollinger breakout, Donchian/Turtle, volatility-targeted momentum,
  pairs-trading z-score — all indicators from scratch.
- **RL agent**: tabular Q-learning over discretised RSI/trend/momentum/
  position state, seeded training, greedy out-of-sample evaluation.
- **Risk**: position sizing by fraction and risk-per-trade, stops,
  max-drawdown kill-switch.
- **Analytics**: Sharpe, Sortino, Calmar, max drawdown, win rate,
  profit factor, ASCII equity curve, CSV export, self-contained HTML
  dashboard (equity + drawdown SVG, trade table, white/orange).
- **Validation**: walk-forward folds; parameter sweep with an explicit
  overfitting warning.
- **Portfolio**: multi-asset target weights with periodic rebalancing.
- **Paper trading**: feed interface + simulated feed, fills order book,
  kill switch, Telegram/webhook alert hooks (**dry-run by default**).
- **Data**: seeded synthetic OHLCV (GBM with bull/bear/sideways
  regimes) and a CSV loader for your real data. JSON/TOML config.

## Docs

[Architecture](docs/architecture.md) ·
[Strategy guide](docs/strategies.md) ·
[Risk guide](docs/risk-guide.md) · [FAQ](docs/faq.md) ·
examples/ has one runnable file per strategy plus portfolio, RL and
paper trading.

## Tests

16 tests: indicator known-values, no-look-ahead, costs hurt, stops and
kill-switch, sizing caps, metrics known-values, walk-forward/sweep,
portfolio rebalancing, RL train/trade, paper fills + dry-run alerts,
reports, CSV/config. CI on Python 3.10–3.12.

## Production version

AtillAI builds production trading/research systems (data pipelines,
statistical validation, risk dashboards) at
[atillai.ir](https://atillai.ir). This open-source repo is the research
core; it never places real orders.

MIT © AtillAI
