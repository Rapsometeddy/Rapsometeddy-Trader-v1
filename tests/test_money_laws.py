import pytest

from research_swarm.money_laws import TradeOutcome, evaluate_sequence


def test_winning_trade_is_good_only_after_all_costs():
    assert TradeOutcome(10, 1, 1, 1).net_pnl == 7
    assert TradeOutcome(10, 1, 1, 1).verdict == "GOOD"


def test_gross_win_can_be_net_loss_after_costs():
    trade = TradeOutcome(2, 1, 1, 1)
    assert trade.net_pnl == -1
    assert trade.verdict == "BAD"


def test_losing_trade_is_bad():
    assert TradeOutcome(-5).verdict == "BAD"


def test_breakeven_is_not_mislabelled_as_profit():
    assert TradeOutcome(3, 1, 1, 1).verdict == "BREAKEVEN"


def test_sequence_reports_net_results():
    report = evaluate_sequence([TradeOutcome(10, 1), TradeOutcome(-3), TradeOutcome(5)])
    assert report["total_net_pnl"] == 10
    assert report["wins"] == 2
    assert report["losses"] == 1
    assert report["mode"] == "research_only"


def test_drawdown_guard_halts_research():
    report = evaluate_sequence([TradeOutcome(100), TradeOutcome(-15)], max_drawdown_fraction=0.10)
    assert report["halt_research"] is True
    assert report["verdict"] == "BAD"


def test_invalid_values_fail_closed():
    with pytest.raises(ValueError):
        _ = TradeOutcome(float("nan")).net_pnl
    with pytest.raises(ValueError):
        _ = TradeOutcome(1, spread_cost=-1).net_pnl
