"""CLI: atillai-tradebot run|compare|paper|sweep|walk-forward|rl"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import load_config
from .data import load_csv, synthetic_ohlcv, synthetic_pair
from .engine import Backtester, buy_and_hold, parameter_sweep, walk_forward
from .paper import PaperTrader, SimulatedFeed
from .report import ascii_curve, equity_csv, html_dashboard
from .rl_agent import QLearningAgent, RlStrategy
from .strategies import (BollingerBreakout, DonchianTurtle, EmaRsiMeanReversion,
                         MacdStrategy, PairsZScore, SmaCrossover,
                         VolatilityTargetedMomentum, default_strategies)

STRATEGIES = {
    "sma_crossover": SmaCrossover, "ema_rsi": EmaRsiMeanReversion,
    "macd": MacdStrategy, "bollinger": BollingerBreakout,
    "donchian": DonchianTurtle, "vol_momentum": VolatilityTargetedMomentum,
}


def _bars(args):
    return load_csv(args.csv) if args.csv else synthetic_ohlcv(n=args.bars, seed=args.seed)


def _print_result(result) -> None:
    print(json.dumps({"strategy": result.strategy, **result.performance.as_row()},
                     indent=2, ensure_ascii=False))
    print(ascii_curve(result.equity_curve))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="atillai-tradebot",
        description="Trading bot backtester (research only, no live trading).")
    parser.add_argument("--csv", help="OHLCV CSV instead of synthetic data")
    parser.add_argument("--bars", type=int, default=750)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--config", help="JSON/TOML config file")
    sub = parser.add_subparsers(dest="command", required=True)
    run_p = sub.add_parser("run"); run_p.add_argument("--strategy", default="sma_crossover",
                                                      choices=list(STRATEGIES))
    run_p.add_argument("--html", help="write HTML dashboard to this path")
    run_p.add_argument("--equity-csv", help="write equity curve CSV to this path")
    sub.add_parser("compare")
    paper_p = sub.add_parser("paper"); paper_p.add_argument("--strategy", default="sma_crossover",
                                                            choices=list(STRATEGIES))
    sub.add_parser("sweep")
    sub.add_parser("walk-forward")
    sub.add_parser("rl")
    args = parser.parse_args(argv)
    bars = _bars(args)
    cfg = load_config(args.config) if args.config else None
    bt = cfg.backtester() if cfg else Backtester()

    if args.command == "run":
        params = cfg.strategy_params if cfg else {}
        result = bt.run(bars, STRATEGIES[args.strategy](**params))
        _print_result(result)
        if args.html:
            Path(args.html).write_text(html_dashboard(result), encoding="utf-8")
            print(f"dashboard: {args.html}")
        if args.equity_csv:
            Path(args.equity_csv).write_text(equity_csv(result), encoding="utf-8")
    elif args.command == "compare":
        _, bars_b = synthetic_pair(n=len(bars), seed=args.seed)
        rows = [buy_and_hold(bars)] + [bt.run(bars, s) for s in default_strategies(bars_b)]
        for result in rows:
            p = result.performance.as_row()
            print(f"{result.strategy:26s} ret {p['total_return_%']:8.2f}%  "
                  f"sharpe {p['sharpe']:6.3f}  maxDD {p['max_dd_%']:7.2f}%  trades {p['trades']}")
        print("\nSynthetic seeded data — illustrative only, not a profit claim.")
    elif args.command == "paper":
        trader = PaperTrader(STRATEGIES[args.strategy]())
        equity = trader.run(SimulatedFeed(bars))
        print(f"fills: {len(trader.fills)}  final equity: {equity[-1]:,.2f}  "
              f"kill switch tripped: {trader.killed}")
    elif args.command == "sweep":
        grid = [{"fast": f, "slow": s} for f in (10, 20, 30) for s in (50, 100, 200) if f < s]
        for params, perf in parameter_sweep(bars, SmaCrossover, grid, bt):
            print(params, "sharpe", round(perf.sharpe, 3))
        print("WARNING: best-of-sweep on the same data = overfitting. Validate walk-forward.")
    elif args.command == "walk-forward":
        for i, result in enumerate(walk_forward(bars, SmaCrossover, backtester=bt)):
            p = result.performance.as_row()
            print(f"fold {i + 1}: ret {p['total_return_%']}% sharpe {p['sharpe']} maxDD {p['max_dd_%']}%")
    elif args.command == "rl":
        split = int(len(bars) * 0.7)
        agent = QLearningAgent()
        returns = agent.train(bars[:split], episodes=30, seed=args.seed)
        print(f"train episode return: first {returns[0]:.4f} last {returns[-1]:.4f}")
        _print_result(bt.run(bars[split:], RlStrategy(agent)))
        print("Out-of-sample on synthetic data; tabular Q-learning is a teaching baseline.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
