"""Paper-trading simulator: a live-feed interface with a simulated feed,
an order book of fills, and a kill switch. No real orders are ever sent —
connecting a broker is deliberately out of scope for this repo."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator, Protocol

from .alerts import AlertHook, NullAlert
from .data import Bar
from .engine import CostConfig
from .risk import DrawdownKillSwitch, RiskConfig
from .strategies import Strategy


class Feed(Protocol):
    def stream(self) -> Iterator[Bar]: ...


@dataclass
class SimulatedFeed:
    bars: list[Bar]

    def stream(self) -> Iterator[Bar]:
        yield from self.bars


@dataclass
class Fill:
    date: str
    side: str  # BUY / SELL
    price: float
    shares: float
    cost: float


@dataclass
class PaperTrader:
    strategy: Strategy
    initial_cash: float = 100_000.0
    costs: CostConfig = field(default_factory=CostConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    alert: AlertHook = field(default_factory=NullAlert)
    fills: list[Fill] = field(default_factory=list)
    equity_curve: list[float] = field(default_factory=list)
    killed: bool = False

    def run(self, feed: Feed) -> list[float]:
        bars: list[Bar] = []
        cash, shares, in_position = self.initial_cash, 0.0, False
        kill = DrawdownKillSwitch(self.risk.max_drawdown_kill)
        for bar in feed.stream():
            bars.append(bar)
            equity = cash + shares * bar.close
            if kill.update(equity) and not self.killed:
                self.killed = True
                self.alert.send(f"KILL SWITCH tripped at {bar.date}: equity {equity:.2f}")
            target = self.strategy.signals(bars)[-1] if len(bars) > 1 else 0.0
            if self.killed:
                target = 0.0
            want_long = target > 0
            if want_long == in_position:
                self.equity_curve.append(cash + shares * bar.close)
                continue
            in_position = want_long
            want = equity * self.risk.max_position_fraction / bar.close if want_long else 0.0
            delta = want - shares
            if abs(delta * bar.close) > 1.0:  # ignore dust
                cost = abs(delta * bar.close) * self.costs.friction_pct
                cash -= delta * bar.close + cost
                shares += delta
                side = "BUY" if delta > 0 else "SELL"
                self.fills.append(Fill(bar.date, side, bar.close, abs(delta), cost))
                self.alert.send(f"{side} {abs(delta):.4f} @ {bar.close:.2f} ({bar.date})")
            self.equity_curve.append(cash + shares * bar.close)
        return self.equity_curve
