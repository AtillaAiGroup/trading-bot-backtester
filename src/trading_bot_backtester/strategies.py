"""Strategies from scratch. A strategy maps price history to a target
position signal per bar: +1 long, 0 flat, -1 short (where allowed).
Signals use only data up to and including that bar; the engine executes
on the NEXT bar's open, so there is no look-ahead bias."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import indicators as ind
from .data import Bar, closes

Signal = list[float]  # target exposure in [-1, 1]


@dataclass
class Strategy:
    name: str
    params: dict = field(default_factory=dict)

    def signals(self, bars: list[Bar]) -> Signal:  # pragma: no cover - overridden
        raise NotImplementedError


def _crossover(fast, slow) -> Signal:
    out: Signal = []
    position = 0.0
    for f, s in zip(fast, slow):
        if f is not None and s is not None:
            position = 1.0 if f > s else 0.0
        out.append(position)
    return out


@dataclass
class SmaCrossover(Strategy):
    def __init__(self, fast: int = 20, slow: int = 50):
        super().__init__("sma_crossover", {"fast": fast, "slow": slow})

    def signals(self, bars):
        c = closes(bars)
        return _crossover(ind.sma(c, self.params["fast"]), ind.sma(c, self.params["slow"]))


@dataclass
class EmaRsiMeanReversion(Strategy):
    """Buy oversold dips above the trend EMA; exit when RSI normalises."""

    def __init__(self, ema_period: int = 50, rsi_period: int = 14,
                 oversold: float = 30.0, exit_rsi: float = 55.0):
        super().__init__("ema_rsi_mean_reversion",
                         {"ema_period": ema_period, "rsi_period": rsi_period,
                          "oversold": oversold, "exit_rsi": exit_rsi})

    def signals(self, bars):
        c = closes(bars)
        trend = ind.ema(c, self.params["ema_period"])
        r = ind.rsi(c, self.params["rsi_period"])
        out: Signal = []
        position = 0.0
        for i, price in enumerate(c):
            if trend[i] is not None and r[i] is not None:
                if position == 0.0 and r[i] < self.params["oversold"] and price > trend[i]:
                    position = 1.0
                elif position == 1.0 and r[i] > self.params["exit_rsi"]:
                    position = 0.0
            out.append(position)
        return out


@dataclass
class MacdStrategy(Strategy):
    def __init__(self, fast: int = 12, slow: int = 26, signal: int = 9):
        super().__init__("macd", {"fast": fast, "slow": slow, "signal": signal})

    def signals(self, bars):
        line, sig, _ = ind.macd(closes(bars), **self.params)
        return _crossover(line, sig)


@dataclass
class BollingerBreakout(Strategy):
    def __init__(self, period: int = 20, num_std: float = 2.0):
        super().__init__("bollinger_breakout", {"period": period, "num_std": num_std})

    def signals(self, bars):
        c = closes(bars)
        upper, mid, _ = ind.bollinger(c, self.params["period"], self.params["num_std"])
        out: Signal = []
        position = 0.0
        for i, price in enumerate(c):
            if upper[i] is not None and mid[i] is not None:
                if price > upper[i]:
                    position = 1.0
                elif price < mid[i]:
                    position = 0.0
            out.append(position)
        return out


@dataclass
class DonchianTurtle(Strategy):
    """Classic Turtle breakout: enter on N-bar high, exit on M-bar low.
    Channels use bars strictly before i, so a breakout is real."""

    def __init__(self, entry: int = 20, exit_: int = 10):
        super().__init__("donchian_turtle", {"entry": entry, "exit": exit_})

    def signals(self, bars):
        highs = [b.high for b in bars]
        lows = [b.low for b in bars]
        c = closes(bars)
        out: Signal = []
        position = 0.0
        e, x = self.params["entry"], self.params["exit"]
        for i, price in enumerate(c):
            if i >= e and price > max(highs[i - e : i]):
                position = 1.0
            elif i >= x and price < min(lows[i - x : i]):
                position = 0.0
            out.append(position)
        return out


@dataclass
class VolatilityTargetedMomentum(Strategy):
    """Time-series momentum scaled to a target volatility (exposure in [0,1])."""

    def __init__(self, lookback: int = 60, vol_window: int = 20, target_vol: float = 0.15):
        super().__init__("vol_target_momentum",
                         {"lookback": lookback, "vol_window": vol_window, "target_vol": target_vol})

    def signals(self, bars):
        c = closes(bars)
        rets = [0.0] + ind.pct_returns(c)
        vol = ind.rolling_std(rets, self.params["vol_window"])
        lb = self.params["lookback"]
        out: Signal = []
        for i in range(len(c)):
            if i < lb or vol[i] in (None, 0.0):
                out.append(0.0)
                continue
            momentum = c[i] / c[i - lb] - 1.0
            ann_vol = vol[i] * (252 ** 0.5)
            exposure = min(1.0, self.params["target_vol"] / ann_vol) if momentum > 0 else 0.0
            out.append(exposure)
        return out


@dataclass
class PairsZScore(Strategy):
    """Pairs trading on the spread z-score. Signal is exposure to asset A
    (the engine trades A; B is the hedge leg — see docs/strategies.md)."""

    def __init__(self, bars_b: list[Bar], window: int = 30,
                 entry_z: float = 2.0, exit_z: float = 0.5):
        super().__init__("pairs_zscore", {"window": window, "entry_z": entry_z, "exit_z": exit_z})
        self.bars_b = bars_b

    def signals(self, bars):
        spread = [a.close - b.close for a, b in zip(bars, self.bars_b)]
        z = ind.zscore(spread, self.params["window"])
        out: Signal = []
        position = 0.0
        for zi in z:
            if zi is not None:
                if position == 0.0 and zi < -self.params["entry_z"]:
                    position = 1.0   # spread cheap: long A / short B
                elif position == 0.0 and zi > self.params["entry_z"]:
                    position = -1.0  # spread rich: short A / long B
                elif position != 0.0 and abs(zi) < self.params["exit_z"]:
                    position = 0.0
            out.append(position)
        return out


def default_strategies(bars_b: list[Bar] | None = None) -> list[Strategy]:
    strategies: list[Strategy] = [
        SmaCrossover(), EmaRsiMeanReversion(), MacdStrategy(),
        BollingerBreakout(), DonchianTurtle(), VolatilityTargetedMomentum(),
    ]
    if bars_b is not None:
        strategies.append(PairsZScore(bars_b))
    return strategies
