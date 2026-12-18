import json

import pytest

from research_swarm.engine import ResearchSwarm, build_agents


def sample_prices():
    closes = [100 + i * 0.2 for i in range(35)]
    highs = [x + 0.3 for x in closes]
    lows = [x - 0.3 for x in closes]
    return closes, highs, lows


def test_builds_more_than_one_hundred_diverse_agents():
    agents = build_agents(120)
    assert len(agents) == 120
    assert len({a.agent_id for a in agents}) == 120
    assert len({a.family for a in agents}) == 12


def test_rejects_unbounded_agent_count():
    with pytest.raises(ValueError):
        build_agents(501)


def test_evaluate_is_research_only_and_returns_all_votes():
    closes, highs, lows = sample_prices()
    result = ResearchSwarm(120).evaluate(closes, highs, lows)
    assert result["mode"] == "research_only"
    assert result["agent_count"] == 120
    assert len(result["votes"]) == 120
    assert result["decision"] in {"RESEARCH_BULLISH", "RESEARCH_BEARISH", "WAIT"}


def test_high_news_risk_forces_wait():
    closes, highs, lows = sample_prices()
    result = ResearchSwarm().evaluate(closes, highs, lows, news_risk="critical")
    assert result["decision"] == "WAIT"
    assert "veto" in result["reason"].lower()


def test_learning_updates_only_the_selected_research_agent():
    swarm = ResearchSwarm()
    agent = swarm.agents[0]
    before = agent.skill
    swarm.learn_from_outcome(agent.agent_id, 1, 0.01)
    assert agent.skill > before
    assert agent.observations == 1


def test_learning_rejects_unknown_agent_and_invalid_signal():
    swarm = ResearchSwarm()
    with pytest.raises(KeyError):
        swarm.learn_from_outcome("missing", 1, 0.01)
    with pytest.raises(ValueError):
        swarm.learn_from_outcome(swarm.agents[0].agent_id, 2, 0.01)


def test_state_round_trip(tmp_path):
    swarm = ResearchSwarm()
    swarm.learn_from_outcome(swarm.agents[0].agent_id, 1, 0.01)
    path = tmp_path / "swarm.json"
    swarm.save_state(path)
    restored = ResearchSwarm()
    restored.load_state(path)
    assert restored.agents[0].observations == 1
    assert restored.agents[0].skill == swarm.agents[0].skill
    assert json.loads(path.read_text())["mode"] == "research_only"
