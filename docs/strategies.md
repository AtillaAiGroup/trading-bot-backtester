# Strategy guide

| Strategy | Idea | Enters | Exits |
|---|---|---|---|
| SMA crossover | trend following | fast SMA > slow SMA | cross back |
| EMA + RSI mean reversion | buy oversold dips in an uptrend | RSI < 30 and price > EMA50 | RSI > 55 |
| MACD | momentum | MACD > signal | MACD < signal |
| Bollinger breakout | volatility breakout | close > upper band | close < middle band |
| Donchian / Turtle | channel breakout | close > prior 20-bar high | close < prior 10-bar low |
| Volatility-targeted momentum | risk-scaled trend | 60-bar momentum > 0, exposure = target_vol / realised_vol (capped 1) | momentum <= 0 |
| Pairs z-score | statistical arbitrage | spread z < -2 long A/short B; z > +2 reverse | \|z\| < 0.5 |
| Q-learning agent | RL baseline | greedy policy over discretised state | greedy policy |

Pairs note: the engine trades asset A with the signed signal; B is the
hedge leg used to form the spread. A production pairs book would size
both legs by beta — treat this as the signal research version.

Every strategy is a teaching/research baseline. None is a recommendation.
