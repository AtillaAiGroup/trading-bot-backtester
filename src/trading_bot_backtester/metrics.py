"""Performance analytics. All ratios annualised with 252 trading days."""
from __future__ import annotations

import math
from dataclasses import dataclass

from .indicators import pct_returns

TRADING_DAYS = 252


@dataclass
class Performance:
    total_return: float
    cagr: float
    sharpe: float
    sortino: float
    calmar: float
    max_drawdown: float
    win_rate: float
    profit_factor: float
    num_trades: int
    final_equity: float

    def as_row(self) -> dict:
        return {
            "total_return_%": round(self.total_return * 100, 2),
            "cagr_%": round(self.cagr * 100, 2),
            "sharpe": round(self.sharpe, 3),
            "sortino": round(self.sortino, 3),
            "calmar": round(self.calmar, 3),
            "max_dd_%": round(self.max_drawdown * 100, 2),
            "win_rate_%": round(self.win_rate * 100, 1),
            "profit_factor": round(self.profit_factor, 3) if math.isfinite(self.profit_factor) else None,
            "trades": self.num_trades,
            "final_equity": round(self.final_equity, 2),
        }


def max_drawdown(equity: list[float]) -> float:
    peak, worst = equity[0], 0.0
    for value in equity:
        peak = max(peak, value)
        worst = min(worst, value / peak - 1.0)
    return worst


def sharpe_ratio(returns: list[float], risk_free: float = 0.0) -> float:
    if len(returns) < 2:
        return 0.0
    excess = [r - risk_free / TRADING_DAYS for r in returns]
    mean = sum(excess) / len(excess)
    var = sum((r - mean) ** 2 for r in excess) / (len(excess) - 1)
    return mean / math.sqrt(var) * math.sqrt(TRADING_DAYS) if var > 1e-24 else 0.0


def sortino_ratio(returns: list[float]) -> float:
    if len(returns) < 2:
        return 0.0
    mean = sum(returns) / len(returns)
    downside = [min(r, 0.0) ** 2 for r in returns]
    dd = math.sqrt(sum(downside) / len(returns))
    return mean / dd * math.sqrt(TRADING_DAYS) if dd > 0 else 0.0


def evaluate(equity: list[float], trade_pnls: list[float]) -> Performance:
    returns = pct_returns(equity)
    total = equity[-1] / equity[0] - 1.0
    years = max(len(equity) / TRADING_DAYS, 1e-9)
    cagr = (equity[-1] / equity[0]) ** (1.0 / years) - 1.0 if equity[-1] > 0 else -1.0
    dd = max_drawdown(equity)
    wins = [p for p in trade_pnls if p > 0]
    losses = [p for p in trade_pnls if p < 0]
    profit_factor = (sum(wins) / abs(sum(losses))) if losses else (math.inf if wins else 0.0)
    return Performance(
        total_return=total, cagr=cagr,
        sharpe=sharpe_ratio(returns), sortino=sortino_ratio(returns),
        calmar=(cagr / abs(dd)) if dd < 0 else 0.0,
        max_drawdown=dd,
        win_rate=(len(wins) / len(trade_pnls)) if trade_pnls else 0.0,
        profit_factor=profit_factor,
        num_trades=len(trade_pnls), final_equity=equity[-1],
    )
