"""Multi-asset portfolio backtest with periodic rebalancing."""
from __future__ import annotations

from dataclasses import dataclass, field

from .data import Bar
from .engine import CostConfig
from .metrics import Performance, evaluate


@dataclass
class PortfolioResult:
    equity_curve: list[float]
    weights_history: list[dict[str, float]]
    performance: Performance
    rebalances: int


@dataclass
class PortfolioBacktester:
    initial_cash: float = 100_000.0
    costs: CostConfig = field(default_factory=CostConfig)
    rebalance_every: int = 21  # bars (~monthly)

    def run(self, assets: dict[str, list[Bar]],
            target_weights: dict[str, float]) -> PortfolioResult:
        names = list(assets)
        n = min(len(v) for v in assets.values())
        total_w = sum(target_weights.values())
        weights = {k: v / total_w for k, v in target_weights.items()}
        cash, holdings = self.initial_cash, {k: 0.0 for k in names}
        equity_curve, history, rebalances = [], [], 0
        for i in range(n):
            prices = {k: assets[k][i].close for k in names}
            equity = cash + sum(holdings[k] * prices[k] for k in names)
            if i % self.rebalance_every == 0:
                for k in names:
                    target_value = equity * weights[k]
                    delta = target_value - holdings[k] * prices[k]
                    cost = abs(delta) * self.costs.friction_pct
                    holdings[k] += delta / prices[k]
                    cash -= delta + cost
                rebalances += 1
                equity = cash + sum(holdings[k] * prices[k] for k in names)
                history.append(dict(weights))
            equity_curve.append(equity)
        return PortfolioResult(equity_curve, history, evaluate(equity_curve, []), rebalances)
