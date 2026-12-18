"""Guardian agents for safe, automatic recovery of research-process faults.

Guardians diagnose and fail closed. They never rewrite source code, alter
strategy parameters, or execute trades.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Guardian:
    guardian_id: str
    responsibility: str


GUARDIANS = (
    Guardian("guardian-input-01", "Validate price arrays and OHLC relationships"),
    Guardian("guardian-state-02", "Validate saved research-state schema"),
    Guardian("guardian-numeric-03", "Detect NaN and infinite values"),
    Guardian("guardian-consensus-04", "Check vote totals and agent population"),
    Guardian("guardian-news-05", "Normalize news-risk labels and fail closed"),
    Guardian("guardian-learning-06", "Enforce bounded learning scores"),
    Guardian("guardian-memory-07", "Detect incompatible persisted memory"),
    Guardian("guardian-data-08", "Reject missing or misaligned observations"),
    Guardian("guardian-regression-09", "Protect benchmark outputs with regression tests"),
    Guardian("guardian-test-10", "Require automated tests before a change is accepted"),
    Guardian("guardian-safety-11", "Block any execution-capable mode"),
    Guardian("guardian-recovery-12", "Produce diagnostics without destructive repair"),
)


def diagnose(result: dict) -> dict:
    """Inspect a research result and recommend safe recovery without changing it."""
    issues = []
    if result.get("mode") != "research_only":
        issues.append("unsafe_mode")
    if result.get("agent_count", 0) != len(result.get("votes", [])):
        issues.append("vote_count_mismatch")
    if result.get("decision") not in {"RESEARCH_BULLISH", "RESEARCH_BEARISH", "WAIT"}:
        issues.append("invalid_decision")
    if result.get("news_risk") in {"high", "critical", "unknown"} and result.get("decision") != "WAIT":
        issues.append("news_veto_bypassed")
    return {
        "guardian_count": len(GUARDIANS),
        "healthy": not issues,
        "issues": issues,
        "recovery": "none_required" if not issues else "fail_closed_and_require_review",
    }
