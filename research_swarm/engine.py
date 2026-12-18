"""Research-only multi-agent market analysis.

This module produces hypothetical BUY/SELL/WAIT research votes. It has no broker
adapter, order API, credentials, or execution functionality.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
from typing import Iterable, Mapping, Sequence

FAMILIES = (
    "trend", "momentum", "mean_reversion", "breakout",
    "volatility", "range", "pullback", "slope",
    "rsi", "macd_proxy", "channel", "regime",
)


@dataclass
class Agent:
    agent_id: str
    family: str
    lookback: int
    threshold: float
    skill: float = 0.0
    observations: int = 0

    @property
    def weight(self) -> float:
        # Keep new agents useful while limiting the influence of a short lucky streak.
        return max(0.25, min(2.0, 1.0 + self.skill))


def build_agents(count: int = 120) -> list[Agent]:
    """Create a deterministic, diverse research population (12 families x variants)."""
    if count < 1 or count > 500:
        raise ValueError("count must be between 1 and 500")
    agents: list[Agent] = []
    for i in range(count):
        family = FAMILIES[i % len(FAMILIES)]
        variant = i // len(FAMILIES)
        agents.append(Agent(
            agent_id=f"{family}-{variant + 1:02d}",
            family=family,
            lookback=5 + (variant % 10) * 3,
            threshold=0.001 + (variant % 5) * 0.001,
        ))
    return agents


def _ema(values: Sequence[float], span: int) -> float:
    alpha = 2.0 / (span + 1)
    result = float(values[0])
    for value in values[1:]:
        result = alpha * float(value) + (1 - alpha) * result
    return result


def _rsi(values: Sequence[float], period: int = 14) -> float:
    if len(values) < period + 1:
        return 50.0
    changes = [float(values[i]) - float(values[i - 1]) for i in range(len(values) - period, len(values))]
    gains = sum(max(x, 0.0) for x in changes) / period
    losses = sum(max(-x, 0.0) for x in changes) / period
    if losses == 0:
        return 100.0 if gains else 50.0
    return 100.0 - (100.0 / (1.0 + gains / losses))


def _signal(agent: Agent, closes: Sequence[float], highs: Sequence[float], lows: Sequence[float]) -> int:
    n = agent.lookback
    if len(closes) < max(n + 2, 22):
        return 0
    recent = [float(x) for x in closes[-n:]]
    previous = float(closes[-n - 1])
    current = float(closes[-1])
    change = (current / previous) - 1 if previous else 0.0
    fast = _ema(closes[-min(8, len(closes)):], 5)
    slow = _ema(closes[-min(21, len(closes)):], 13)
    rsi = _rsi(closes)
    prior_high = max(float(x) for x in highs[-n-1:-1])
    prior_low = min(float(x) for x in lows[-n-1:-1])
    width = max(prior_high - prior_low, 1e-12)
    midpoint = (prior_high + prior_low) / 2
    family = agent.family
    t = agent.threshold

    if family in ("trend", "regime"):
        return 1 if fast > slow and change > t else (-1 if fast < slow and change < -t else 0)
    if family in ("momentum", "slope"):
        return 1 if change > t else (-1 if change < -t else 0)
    if family in ("mean_reversion", "rsi"):
        return 1 if rsi < 35 else (-1 if rsi > 65 else 0)
    if family in ("breakout", "channel"):
        return 1 if current > prior_high else (-1 if current < prior_low else 0)
    if family == "volatility":
        return 1 if change > t * 2 else (-1 if change < -t * 2 else 0)
    if family == "range":
        return 1 if current < midpoint - width * 0.3 else (-1 if current > midpoint + width * 0.3 else 0)
    if family == "pullback":
        return 1 if fast > slow and current < fast else (-1 if fast < slow and current > fast else 0)
    if family == "macd_proxy":
        spread = fast - slow
        return 1 if spread > abs(current) * t else (-1 if spread < -abs(current) * t else 0)
    return 0


class ResearchSwarm:
    """Weighted voting and outcome learning; never submits or manages orders."""

    def __init__(self, count: int = 120, learning_rate: float = 0.08):
        self.agents = build_agents(count)
        self.learning_rate = min(max(float(learning_rate), 0.001), 0.25)

    def evaluate(
        self,
        closes: Sequence[float],
        highs: Sequence[float] | None = None,
        lows: Sequence[float] | None = None,
        news_risk: str = "normal",
    ) -> dict:
        if len(closes) < 25:
            raise ValueError("at least 25 closing prices are required")
        highs = highs or closes
        lows = lows or closes
        if len(highs) != len(closes) or len(lows) != len(closes):
            raise ValueError("OHLC arrays must have equal lengths")

        votes = []
        totals = {-1: 0.0, 0: 0.0, 1: 0.0}
        for agent in self.agents:
            signal = _signal(agent, closes, highs, lows)
            totals[signal] += agent.weight
            votes.append({"agent_id": agent.agent_id, "family": agent.family,
                          "signal": signal, "weight": round(agent.weight, 4)})
        total_weight = sum(totals.values()) or 1.0
        directional = (totals[1] - totals[-1]) / total_weight
        if news_risk.lower() in {"high", "critical", "unknown"}:
            decision = "WAIT"
            reason = "News-risk veto: high-impact or uncertain event conditions."
        elif directional >= 0.20:
            decision, reason = "RESEARCH_BULLISH", "Weighted agent consensus."
        elif directional <= -0.20:
            decision, reason = "RESEARCH_BEARISH", "Weighted agent consensus."
        else:
            decision, reason = "WAIT", "No sufficiently strong consensus."
        return {
            "mode": "research_only",
            "decision": decision,
            "reason": reason,
            "agent_count": len(self.agents),
            "family_count": len(FAMILIES),
            "bullish_weight": round(totals[1], 4),
            "bearish_weight": round(totals[-1], 4),
            "neutral_weight": round(totals[0], 4),
            "directional_score": round(directional, 4),
            "news_risk": news_risk,
            "votes": votes,
        }

    def learn_from_outcome(self, agent_id: str, signal: int, forward_return: float) -> None:
        """Update an agent's research score after a hypothetical outcome is known.

        signal must be -1, 0 or +1. forward_return is a decimal return, not currency.
        """
        if signal not in (-1, 0, 1):
            raise ValueError("signal must be -1, 0 or 1")
        if not math.isfinite(float(forward_return)):
            raise ValueError("forward_return must be finite")
        agent = next((a for a in self.agents if a.agent_id == agent_id), None)
        if agent is None:
            raise KeyError(agent_id)
        reward = max(-1.0, min(1.0, signal * float(forward_return) * 100))
        agent.skill = max(-0.75, min(1.0,
            (1 - self.learning_rate) * agent.skill + self.learning_rate * reward))
        agent.observations += 1

    def save_state(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps({
            "schema_version": 1,
            "mode": "research_only",
            "agents": [asdict(agent) for agent in self.agents],
        }, indent=2) + "\n", encoding="utf-8")

    def load_state(self, path: str | Path) -> None:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("schema_version") != 1 or payload.get("mode") != "research_only":
            raise ValueError("unsupported or unsafe swarm state")
        by_id = {a.agent_id: a for a in self.agents}
        for item in payload.get("agents", []):
            agent = by_id.get(item.get("agent_id"))
            if agent is None:
                continue
            agent.skill = max(-0.75, min(1.0, float(item.get("skill", 0.0))))
            agent.observations = max(0, int(item.get("observations", 0)))
