"""Risk management: position sizing, stops, drawdown kill-switch."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RiskConfig:
    max_position_fraction: float = 0.95   # of equity per position
    risk_per_trade: float = 0.02          # fraction of equity risked to stop
    stop_loss_pct: float | None = 0.08    # exit if position falls this far
    take_profit_pct: float | None = None
    max_drawdown_kill: float | None = 0.25  # halt trading beyond this DD


def position_size(equity: float, price: float, cfg: RiskConfig,
                  stop_distance_pct: float | None = None) -> float:
    """Shares to buy: capped by max fraction, and by risk-per-trade / stop."""
    if equity <= 0 or price <= 0:
        return 0.0
    shares = equity * cfg.max_position_fraction / price
    if stop_distance_pct:
        risk_shares = equity * cfg.risk_per_trade / (price * stop_distance_pct)
        shares = min(shares, risk_shares)
    return shares


class DrawdownKillSwitch:
    def __init__(self, max_drawdown: float | None):
        self.max_drawdown = max_drawdown
        self.peak = 0.0
        self.tripped = False

    def update(self, equity: float) -> bool:
        self.peak = max(self.peak, equity)
        if self.max_drawdown is not None and self.peak > 0:
            if equity / self.peak - 1.0 <= -self.max_drawdown:
                self.tripped = True
        return self.tripped
