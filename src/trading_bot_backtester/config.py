"""Config file support (JSON; TOML via stdlib tomllib on Python 3.11+)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .engine import Backtester, CostConfig
from .risk import RiskConfig


@dataclass
class BotConfig:
    initial_cash: float = 100_000.0
    strategy: str = "sma_crossover"
    strategy_params: dict = field(default_factory=dict)
    costs: CostConfig = field(default_factory=CostConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    allow_short: bool = False

    def backtester(self) -> Backtester:
        return Backtester(self.initial_cash, self.costs, self.risk, self.allow_short)


def load_config(path: str | Path) -> BotConfig:
    path = Path(path)
    if path.suffix == ".toml":
        import tomllib
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    else:
        raw = json.loads(path.read_text(encoding="utf-8"))
    return BotConfig(
        initial_cash=raw.get("initial_cash", 100_000.0),
        strategy=raw.get("strategy", "sma_crossover"),
        strategy_params=raw.get("strategy_params", {}),
        costs=CostConfig(**raw.get("costs", {})),
        risk=RiskConfig(**raw.get("risk", {})),
        allow_short=raw.get("allow_short", False),
    )
