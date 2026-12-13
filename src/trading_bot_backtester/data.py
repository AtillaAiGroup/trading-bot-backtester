"""Market data: seeded synthetic OHLCV (GBM with volatility regimes) + CSV loader."""
from __future__ import annotations

import csv
import math
import random
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Bar:
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


def synthetic_ohlcv(
    n: int = 750,
    seed: int = 42,
    start_price: float = 100.0,
    annual_vol: float = 0.25,
    drift: float = 0.08,
    regime_switch_p: float = 0.02,
) -> list[Bar]:
    """Geometric Brownian motion with bull/bear/sideways drift regimes.

    Fully deterministic for a given seed. Synthetic data only — it is a
    test fixture for the engine, never evidence a strategy works live.
    """
    rng = random.Random(seed)
    dt = 1.0 / 252.0
    regimes = [(drift, annual_vol), (-drift * 1.4, annual_vol * 1.8), (0.0, annual_vol * 0.6)]
    regime = 0
    price = start_price
    bars: list[Bar] = []
    for i in range(n):
        if rng.random() < regime_switch_p:
            regime = rng.randrange(len(regimes))
        mu, sigma = regimes[regime]
        shock = rng.gauss(0.0, 1.0)
        open_ = price
        close = price * math.exp((mu - 0.5 * sigma**2) * dt + sigma * math.sqrt(dt) * shock)
        high = max(open_, close) * (1.0 + abs(rng.gauss(0.0, sigma * math.sqrt(dt) * 0.5)))
        low = min(open_, close) * (1.0 - abs(rng.gauss(0.0, sigma * math.sqrt(dt) * 0.5)))
        volume = 1_000_000.0 * (1.0 + abs(shock))
        bars.append(Bar(f"bar-{i:04d}", open_, high, low, close, volume))
        price = close
    return bars


def synthetic_pair(n: int = 750, seed: int = 7) -> tuple[list[Bar], list[Bar]]:
    """Two cointegrated-looking series: B tracks A with mean-reverting spread."""
    rng = random.Random(seed)
    a = synthetic_ohlcv(n=n, seed=seed)
    spread = 0.0
    b: list[Bar] = []
    for bar in a:
        spread = 0.92 * spread + rng.gauss(0.0, 0.8)
        close = bar.close + spread
        b.append(Bar(bar.date, close, close * 1.002, close * 0.998, close, bar.volume))
    return a, b


def load_csv(path: str | Path) -> list[Bar]:
    """Load OHLCV CSV with header: date,open,high,low,close[,volume]."""
    bars: list[Bar] = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            bars.append(
                Bar(
                    date=row["date"],
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row.get("volume") or 0.0),
                )
            )
    if not bars:
        raise ValueError(f"no bars in {path}")
    return bars


def closes(bars: list[Bar]) -> list[float]:
    return [b.close for b in bars]
