"""RL-style Q-learning trading agent.

State: discretised (RSI bucket, trend bucket, momentum bucket, position).
Actions: flat / long. Reward: next-bar return when long, minus a switching
cost. Trained on seeded synthetic data with epsilon-greedy exploration;
evaluation is greedy and out-of-sample. This is a teaching baseline —
tabular Q-learning on 54 states will not beat a real market, and the
README reports its honest measured numbers."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from . import indicators as ind
from .data import Bar, closes

State = tuple[int, int, int, int]


def _features(bars: list[Bar]) -> list[tuple[int, int, int] | None]:
    c = closes(bars)
    r = ind.rsi(c, 14)
    trend = ind.sma(c, 50)
    out = []
    for i in range(len(c)):
        if r[i] is None or trend[i] is None or i < 10:
            out.append(None)
            continue
        rsi_b = 0 if r[i] < 35 else (2 if r[i] > 65 else 1)
        trend_b = 1 if c[i] > trend[i] else 0
        mom = c[i] / c[i - 10] - 1.0
        mom_b = 0 if mom < -0.02 else (2 if mom > 0.02 else 1)
        out.append((rsi_b, trend_b, mom_b))
    return out


@dataclass
class QLearningAgent:
    alpha: float = 0.1
    gamma: float = 0.95
    epsilon: float = 0.15
    switch_cost: float = 0.001
    q: dict[State, list[float]] = field(default_factory=dict)

    def _q(self, state: State) -> list[float]:
        return self.q.setdefault(state, [0.0, 0.0])

    def train(self, bars: list[Bar], episodes: int = 30, seed: int = 42) -> list[float]:
        rng = random.Random(seed)
        feats, c = _features(bars), closes(bars)
        episode_returns = []
        for _ in range(episodes):
            position, total = 0, 0.0
            for i in range(len(bars) - 1):
                if feats[i] is None or feats[i + 1] is None:
                    continue
                state = (*feats[i], position)
                action = rng.randrange(2) if rng.random() < self.epsilon \
                    else max(range(2), key=lambda a: self._q(state)[a])
                reward = action * (c[i + 1] / c[i] - 1.0)
                if action != position:
                    reward -= self.switch_cost
                next_state = (*feats[i + 1], action)
                td = reward + self.gamma * max(self._q(next_state)) - self._q(state)[action]
                self._q(state)[action] += self.alpha * td
                total += reward
                position = action
            episode_returns.append(total)
        return episode_returns

    def signals(self, bars: list[Bar]) -> list[float]:
        """Greedy policy as a strategy signal (engine-compatible)."""
        feats = _features(bars)
        position, out = 0, []
        for f in feats:
            if f is not None:
                state = (*f, position)
                position = max(range(2), key=lambda a: self._q(state)[a])
            out.append(float(position))
        return out


@dataclass
class RlStrategy:
    agent: QLearningAgent
    name: str = "q_learning_agent"
    params: dict = field(default_factory=dict)

    def signals(self, bars: list[Bar]) -> list[float]:
        return self.agent.signals(bars)
