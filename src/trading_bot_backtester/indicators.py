"""Technical indicators from scratch. Each returns a list aligned with the
input, using None during the warm-up period (no look-ahead, ever)."""
from __future__ import annotations

import math

Series = list[float | None]


def sma(values: list[float], period: int) -> Series:
    out: Series = [None] * len(values)
    window = 0.0
    for i, v in enumerate(values):
        window += v
        if i >= period:
            window -= values[i - period]
        if i >= period - 1:
            out[i] = window / period
    return out


def ema(values: list[float], period: int) -> Series:
    out: Series = [None] * len(values)
    if len(values) < period:
        return out
    k = 2.0 / (period + 1)
    current = sum(values[:period]) / period
    out[period - 1] = current
    for i in range(period, len(values)):
        current = values[i] * k + current * (1 - k)
        out[i] = current
    return out


def rsi(values: list[float], period: int = 14) -> Series:
    """Wilder's RSI."""
    out: Series = [None] * len(values)
    if len(values) <= period:
        return out
    gains = losses = 0.0
    for i in range(1, period + 1):
        diff = values[i] - values[i - 1]
        gains += max(diff, 0.0)
        losses += max(-diff, 0.0)
    avg_gain, avg_loss = gains / period, losses / period
    out[period] = 100.0 if avg_loss == 0 else 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)
    for i in range(period + 1, len(values)):
        diff = values[i] - values[i - 1]
        avg_gain = (avg_gain * (period - 1) + max(diff, 0.0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-diff, 0.0)) / period
        out[i] = 100.0 if avg_loss == 0 else 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)
    return out


def macd(values: list[float], fast: int = 12, slow: int = 26, signal: int = 9):
    """Return (macd_line, signal_line, histogram)."""
    fast_ema, slow_ema = ema(values, fast), ema(values, slow)
    line: Series = [
        (f - s) if (f is not None and s is not None) else None
        for f, s in zip(fast_ema, slow_ema)
    ]
    valid = [v for v in line if v is not None]
    sig_valid = ema(valid, signal)
    sig: Series = [None] * len(values)
    offset = len(values) - len(valid)
    for i, v in enumerate(sig_valid):
        sig[offset + i] = v
    hist: Series = [
        (m - s) if (m is not None and s is not None) else None for m, s in zip(line, sig)
    ]
    return line, sig, hist


def bollinger(values: list[float], period: int = 20, num_std: float = 2.0):
    """Return (upper, middle, lower) using population std, as is standard."""
    mid = sma(values, period)
    upper: Series = [None] * len(values)
    lower: Series = [None] * len(values)
    for i in range(period - 1, len(values)):
        window = values[i - period + 1 : i + 1]
        mean = mid[i]
        assert mean is not None
        var = sum((v - mean) ** 2 for v in window) / period
        sd = math.sqrt(var)
        upper[i] = mean + num_std * sd
        lower[i] = mean - num_std * sd
    return upper, mid, lower


def rolling_std(values: list[float], period: int) -> Series:
    out: Series = [None] * len(values)
    for i in range(period - 1, len(values)):
        window = values[i - period + 1 : i + 1]
        mean = sum(window) / period
        out[i] = math.sqrt(sum((v - mean) ** 2 for v in window) / (period - 1))
    return out


def rolling_max(values: list[float], period: int) -> Series:
    return [None if i < period - 1 else max(values[i - period + 1 : i + 1]) for i in range(len(values))]


def rolling_min(values: list[float], period: int) -> Series:
    return [None if i < period - 1 else min(values[i - period + 1 : i + 1]) for i in range(len(values))]


def zscore(values: list[float], period: int) -> Series:
    mean = sma(values, period)
    sd = rolling_std(values, period)
    return [
        ((v - m) / s) if (m is not None and s not in (None, 0.0)) else None
        for v, m, s in zip(values, mean, sd)
    ]


def pct_returns(values: list[float]) -> list[float]:
    return [values[i] / values[i - 1] - 1.0 for i in range(1, len(values))]
