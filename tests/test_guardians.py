from research_swarm.engine import ResearchSwarm
from research_swarm.guardians import GUARDIANS, diagnose


def test_twelve_guardians_registered():
    assert len(GUARDIANS) == 12


def test_guardians_accept_healthy_research_result():
    prices = [100 + i * 0.2 for i in range(35)]
    result = ResearchSwarm().evaluate(prices, [x + .3 for x in prices], [x - .3 for x in prices])
    report = diagnose(result)
    assert report["healthy"] is True
    assert report["recovery"] == "none_required"


def test_guardians_fail_closed_on_news_veto_bypass():
    report = diagnose({
        "mode": "research_only", "agent_count": 1, "votes": [{}],
        "decision": "RESEARCH_BULLISH", "news_risk": "critical",
    })
    assert report["healthy"] is False
    assert "news_veto_bypassed" in report["issues"]
    assert report["recovery"] == "fail_closed_and_require_review"
