"""Outcome laws for evaluating hypothetical trades; research only.

Positive net P&L is favourable; negative net P&L is unfavourable.
Risk-adjusted consistency matters more than win rate or one large winner.
"""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class TradeOutcome:
    gross_pnl: float
    spread_cost: float = 0.0
    commission: float = 0.0
    slippage_cost: float = 0.0

    @property
    def net_pnl(self) -> float:
        values = (self.gross_pnl, self.spread_cost, self.commission, self.slippage_cost)
        if any(not math.isfinite(float(x)) for x in values):
            raise ValueError("P&L and costs must be finite")
        if any(float(x) < 0 for x in values[1:]):
            raise ValueError("costs cannot be negative")
        return float(self.gross_pnl) - sum(float(x) for x in values[1:])

    @property
    def verdict(self) -> str:
        net = self.net_pnl
        return "GOOD" if net > 0 else ("BAD" if net < 0 else "BREAKEVEN")


def evaluate_sequence(outcomes: list[TradeOutcome], max_drawdown_fraction: float = 0.10) -> dict:
    """Evaluate a chronological sequence using net P&L and a fail-closed DD guard."""
    if not 0 < max_drawdown_fraction <= 1:
        raise ValueError("max_drawdown_fraction must be in (0, 1]")
    equity = peak = 0.0
    max_drawdown = 0.0
    wins = losses = breakeven = 0
    total_net = 0.0
    for outcome in outcomes:
        net = outcome.net_pnl
        total_net += net
        equity += net
        peak = max(peak, equity)
        if peak > 0:
            max_drawdown = max(max_drawdown, (peak - equity) / peak)
        if net > 0:
            wins += 1
        elif net < 0:
            losses += 1
        else:
            breakeven += 1
    blocked = max_drawdown >= max_drawdown_fraction
    return {
        "mode": "research_only",
        "total_net_pnl": round(total_net, 8),
        "wins": wins,
        "losses": losses,
        "breakeven": breakeven,
        "max_drawdown_fraction": round(max_drawdown, 8),
        "halt_research": blocked,
        "verdict": "GOOD" if total_net > 0 and not blocked else ("BAD" if total_net < 0 or blocked else "BREAKEVEN"),
        "law": "Net profits are favourable; net losses are unfavourable; risk limits override profit targets.",
    }
