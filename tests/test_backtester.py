import math

import pytest

from trading_bot_backtester import indicators as ind
from trading_bot_backtester.alerts import TelegramAlert, WebhookAlert
from trading_bot_backtester.config import load_config
from trading_bot_backtester.data import Bar, load_csv, synthetic_ohlcv, synthetic_pair
from trading_bot_backtester.engine import (Backtester, CostConfig, buy_and_hold,
                                           parameter_sweep, walk_forward)
from trading_bot_backtester.metrics import evaluate, max_drawdown, sharpe_ratio
from trading_bot_backtester.paper import PaperTrader, SimulatedFeed
from trading_bot_backtester.portfolio import PortfolioBacktester
from trading_bot_backtester.report import ascii_curve, equity_csv, html_dashboard
from trading_bot_backtester.risk import DrawdownKillSwitch, RiskConfig, position_size
from trading_bot_backtester.rl_agent import QLearningAgent, RlStrategy
from trading_bot_backtester.strategies import (DonchianTurtle, PairsZScore,
                                               SmaCrossover, default_strategies)


@pytest.fixture(scope="module")
def bars():
    return synthetic_ohlcv(n=750, seed=42)


def test_synthetic_deterministic_and_valid(bars):
    assert synthetic_ohlcv(n=750, seed=42) == bars
    assert all(b.high >= max(b.open, b.close) >= min(b.open, b.close) >= b.low > 0 for b in bars)


def test_indicators_known_values():
    assert ind.sma([1, 2, 3, 4], 2) == [None, 1.5, 2.5, 3.5]
    assert ind.rsi(list(range(1, 30)), 14)[-1] == 100.0
    line, sig, hist = ind.macd([float(i) for i in range(60)])
    assert line[-1] is not None and sig[-1] is not None and hist[-1] is not None
    upper, mid, lower = ind.bollinger([10.0] * 30)
    assert upper[-1] == mid[-1] == lower[-1] == 10.0


def test_no_lookahead_signal_uses_past_only(bars):
    strategy = SmaCrossover()
    full = strategy.signals(bars)
    truncated = strategy.signals(bars[:400])
    assert full[:400] == truncated


def test_all_strategies_run_with_costs(bars):
    _, bars_b = synthetic_pair(n=len(bars), seed=42)
    for strategy in default_strategies(bars_b):
        result = Backtester(allow_short=True).run(bars, strategy)
        assert len(result.equity_curve) == len(bars)
        assert result.performance.final_equity > 0
        assert all(math.isfinite(v) for v in result.equity_curve)


def test_costs_reduce_equity(bars):
    free = Backtester(costs=CostConfig(0, 0, 0)).run(bars, SmaCrossover())
    costly = Backtester(costs=CostConfig(0.01, 0.01, 0.01)).run(bars, SmaCrossover())
    assert costly.performance.final_equity < free.performance.final_equity


def test_stop_loss_and_kill_switch():
    crash = [Bar(f"d{i}", 100 - i * 3, 101 - i * 3, 99 - i * 3, 100 - i * 3) for i in range(20)]
    result = Backtester(risk=RiskConfig(stop_loss_pct=0.05)).run(
        [Bar("up", 90, 91, 89, 90)] * 60 + crash, SmaCrossover(2, 5))
    assert result.performance.max_drawdown > -0.6
    kill = DrawdownKillSwitch(0.2)
    assert not kill.update(100) and kill.update(79) and kill.tripped


def test_position_sizing_caps():
    cfg = RiskConfig(max_position_fraction=0.5, risk_per_trade=0.01)
    assert position_size(10_000, 100, cfg) == 50
    assert position_size(10_000, 100, cfg, stop_distance_pct=0.1) == 10


def test_metrics_known_values():
    assert max_drawdown([100, 120, 60, 90]) == pytest.approx(-0.5)
    assert sharpe_ratio([0.01] * 50) == 0.0  # zero variance guard
    perf = evaluate([100, 110, 121], [10, -5, 20])
    assert perf.win_rate == pytest.approx(2 / 3)
    assert perf.profit_factor == pytest.approx(6.0)


def test_buy_and_hold_matches_price(bars):
    result = buy_and_hold(bars)
    assert result.equity_curve[-1] == pytest.approx(100_000 * bars[-1].close / bars[0].close)


def test_walk_forward_and_sweep(bars):
    folds = walk_forward(bars, SmaCrossover, folds=3)
    assert len(folds) == 3
    rows = parameter_sweep(bars, SmaCrossover, [{"fast": 10, "slow": 50}])
    assert rows[0][0]["fast"] == 10


def test_portfolio_rebalancing(bars):
    _, bars_b = synthetic_pair(n=len(bars), seed=1)
    result = PortfolioBacktester(rebalance_every=21).run(
        {"A": bars, "B": bars_b}, {"A": 0.6, "B": 0.4})
    assert len(result.equity_curve) == len(bars) and result.rebalances > 10


def test_rl_agent_trains_and_trades(bars):
    agent = QLearningAgent()
    returns = agent.train(bars[:500], episodes=5, seed=42)
    assert len(returns) == 5 and agent.q
    result = Backtester().run(bars[500:], RlStrategy(agent))
    assert len(result.equity_curve) == 250


def test_paper_trader_fills_and_alerts_dry_run(bars):
    alert = WebhookAlert(url="https://example.invalid/hook")  # dry_run default
    trader = PaperTrader(SmaCrossover(), alert=alert)
    equity = trader.run(SimulatedFeed(bars))
    assert len(equity) == len(bars) and trader.fills
    assert alert.sent and alert.send("x") is False  # nothing transmitted
    assert TelegramAlert().send("x") is False


def test_reports(bars):
    result = Backtester().run(bars, DonchianTurtle())
    assert "*" in ascii_curve(result.equity_curve)
    assert equity_csv(result).startswith("bar,equity")
    page = html_dashboard(result)
    assert "<svg" in page and "No profit is promised" in page and "http" not in page.split("<style>")[0]


def test_csv_and_config(tmp_path, bars):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("date,open,high,low,close,volume\n" + "\n".join(
        f"{b.date},{b.open},{b.high},{b.low},{b.close},{b.volume}" for b in bars[:10]))
    assert len(load_csv(csv_path)) == 10
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text('{"strategy": "macd", "risk": {"stop_loss_pct": 0.05}}')
    cfg = load_config(cfg_path)
    assert cfg.strategy == "macd" and cfg.risk.stop_loss_pct == 0.05


def test_pairs_signal_range():
    a, b = synthetic_pair(n=300, seed=3)
    signals = PairsZScore(b).signals(a)
    assert set(signals) <= {-1.0, 0.0, 1.0}
