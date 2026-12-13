"""Event-driven backtesting engine.

Timeline per bar i: strategy signal from bar i-1 executes at bar i open
(no look-ahead); stops/targets checked intrabar against high/low;
equity marked at bar i close. Costs: commission + slippage + half-spread
applied on every fill, in the adverse direction."""
from __future__ import annotations

from dataclasses import dataclass, field

from .data import Bar
from .metrics import Performance, evaluate
from .risk import DrawdownKillSwitch, RiskConfig, position_size
from .strategies import Strategy


@dataclass
class CostConfig:
    commission_pct: float = 0.001   # 0.10% per fill
    slippage_pct: float = 0.0005    # 0.05% adverse
    spread_pct: float = 0.0004      # half-spread 0.02% each side

    @property
    def friction_pct(self) -> float:
        return self.commission_pct + self.slippage_pct + self.spread_pct / 2


@dataclass
class Trade:
    entry_date: str
    exit_date: str
    direction: float
    entry_price: float
    exit_price: float
    shares: float
    pnl: float
    reason: str


@dataclass
class BacktestResult:
    strategy: str
    equity_curve: list[float]
    trades: list[Trade]
    performance: Performance
    killed: bool = False


@dataclass
class Backtester:
    initial_cash: float = 100_000.0
    costs: CostConfig = field(default_factory=CostConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    allow_short: bool = False

    def run(self, bars: list[Bar], strategy: Strategy) -> BacktestResult:
        signals = strategy.signals(bars)
        cash, shares = self.initial_cash, 0.0
        entry_price, entry_date, direction = 0.0, "", 0.0
        equity_curve: list[float] = []
        trades: list[Trade] = []
        kill = DrawdownKillSwitch(self.risk.max_drawdown_kill)

        def close_position(date: str, raw_price: float, reason: str) -> None:
            nonlocal cash, shares
            fill = raw_price * (1 - self.costs.friction_pct) if direction > 0 \
                else raw_price * (1 + self.costs.friction_pct)
            pnl = direction * shares * (fill - entry_price)
            cash += shares * fill if direction > 0 else shares * (2 * entry_price - fill)
            trades.append(Trade(entry_date, date, direction, entry_price, fill, shares, pnl, reason))
            shares = 0.0

        for i, bar in enumerate(bars):
            equity = cash + (shares * bar.open if direction > 0
                             else shares * (2 * entry_price - bar.open) if shares else 0.0)
            if kill.update(equity) and shares:
                close_position(bar.date, bar.open, "drawdown_kill_switch")
            target = signals[i - 1] if i > 0 else 0.0
            if not self.allow_short:
                target = max(target, 0.0)
            if kill.tripped:
                target = 0.0
            want_direction = 1.0 if target > 0 else (-1.0 if target < 0 else 0.0)
            if shares and want_direction != direction:
                close_position(bar.date, bar.open, "signal_exit")
            if not shares and want_direction != 0.0:
                exposure = min(abs(target), 1.0)
                size = position_size(equity * exposure, bar.open, self.risk,
                                     self.risk.stop_loss_pct)
                if size > 0:
                    direction = want_direction
                    entry_price = bar.open * (1 + self.costs.friction_pct) if direction > 0 \
                        else bar.open * (1 - self.costs.friction_pct)
                    entry_date, shares = bar.date, size
                    cash -= shares * entry_price if direction > 0 else 0.0
                    if direction < 0:
                        cash -= shares * entry_price  # margin held
            if shares:  # intrabar stops / targets
                if direction > 0:
                    if self.risk.stop_loss_pct and bar.low <= entry_price * (1 - self.risk.stop_loss_pct):
                        close_position(bar.date, entry_price * (1 - self.risk.stop_loss_pct), "stop_loss")
                    elif self.risk.take_profit_pct and bar.high >= entry_price * (1 + self.risk.take_profit_pct):
                        close_position(bar.date, entry_price * (1 + self.risk.take_profit_pct), "take_profit")
                else:
                    if self.risk.stop_loss_pct and bar.high >= entry_price * (1 + self.risk.stop_loss_pct):
                        close_position(bar.date, entry_price * (1 + self.risk.stop_loss_pct), "stop_loss")
            equity_curve.append(
                cash + (shares * bar.close if direction > 0
                        else shares * (2 * entry_price - bar.close) if shares else 0.0))
        if shares:
            close_position(bars[-1].date, bars[-1].close, "end_of_data")
            equity_curve[-1] = cash
        return BacktestResult(strategy.name, equity_curve, trades,
                              evaluate(equity_curve, [t.pnl for t in trades]), kill.tripped)


def buy_and_hold(bars: list[Bar], initial_cash: float = 100_000.0) -> BacktestResult:
    equity = [initial_cash * b.close / bars[0].close for b in bars]
    return BacktestResult("buy_and_hold", equity, [], evaluate(equity, []))


def walk_forward(bars: list[Bar], make_strategy, folds: int = 4,
                 backtester: Backtester | None = None) -> list[BacktestResult]:
    """Expanding-window walk-forward: strategy params are fixed a priori;
    each fold is tested only on its out-of-sample segment."""
    bt = backtester or Backtester()
    results = []
    fold_size = len(bars) // (folds + 1)
    for f in range(folds):
        train_end = fold_size * (f + 1)
        test = bars[train_end: train_end + fold_size]
        warmup = bars[max(0, train_end - 120): train_end]
        result = bt.run(warmup + test, make_strategy())
        results.append(result)
    return results


def parameter_sweep(bars: list[Bar], make_strategy, param_grid: list[dict],
                    backtester: Backtester | None = None) -> list[tuple[dict, Performance]]:
    """WARNING: picking the best row of a sweep on the same data is
    overfitting. Use walk_forward to validate any winner out-of-sample."""
    bt = backtester or Backtester()
    return [(params, bt.run(bars, make_strategy(**params)).performance)
            for params in param_grid]
