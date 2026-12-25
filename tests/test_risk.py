import dataclasses
from decimal import Decimal as D

import pytest

from atlas.config import RiskLimits
from atlas.risk_management.limits import PortfolioState, RiskManager, position_size

LIMITS = RiskLimits()


def make_state(**overrides) -> PortfolioState:
    base = dict(
        equity=D("10000"),
        peak_equity=D("10000"),
        day_start_equity=D("10000"),
        exposures={},
    )
    base.update(overrides)
    return PortfolioState(**base)


def test_position_size_risks_exactly_the_allowed_fraction():
    # капитал 10 000, риск 0.5% = 50; стоп в одной единице от входа -> 50 штук
    assert position_size(D("10000"), D("0.005"), D("100"), D("99")) == D("50")


def test_position_size_rejects_zero_stop_distance():
    with pytest.raises(ValueError):
        position_size(D("10000"), D("0.005"), D("100"), D("100"))


def test_small_trade_within_all_limits_is_approved():
    manager = RiskManager(LIMITS)
    verdict = manager.check_new_position(make_state(), "AAAUSDT", D("1000"), D("20"))
    assert verdict.approved is True
    assert verdict.reasons == ()


def test_too_much_risk_on_one_trade_is_rejected():
    manager = RiskManager(LIMITS)
    verdict = manager.check_new_position(make_state(), "AAAUSDT", D("1000"), D("500"))
    assert verdict.approved is False
    assert any("риск на сделку" in r for r in verdict.reasons)


def test_single_asset_concentration_is_rejected():
    manager = RiskManager(LIMITS)
    state = make_state(exposures={"AAAUSDT": D("1900")})
    verdict = manager.check_new_position(state, "AAAUSDT", D("200"), D("10"))
    assert verdict.approved is False
    assert any("одном активе" in r for r in verdict.reasons)


def test_position_limit_blocks_new_symbols_only():
    manager = RiskManager(LIMITS)
    state = make_state(exposures={f"SYM{i}": D("100") for i in range(5)})
    assert manager.check_new_position(state, "NEW", D("100"), D("1")).approved is False
    # добавка к уже открытой позиции не увеличивает счётчик позиций
    assert manager.check_new_position(state, "SYM0", D("100"), D("1")).approved is True


def test_total_exposure_cannot_exceed_capital_without_leverage():
    loose = RiskLimits(max_asset_exposure=D("1.0"), max_total_exposure=D("1.0"))
    manager = RiskManager(loose)
    state = make_state(exposures={"A": D("6000"), "B": D("3000")})
    verdict = manager.check_new_position(state, "C", D("2000"), D("1"))
    assert verdict.approved is False
    assert any("плеча нет" in r for r in verdict.reasons)


def test_daily_loss_halts_new_entries():
    manager = RiskManager(LIMITS)
    state = make_state(equity=D("9750"))  # дневной убыток 2.5% при пределе 2%
    verdict = manager.check_new_position(state, "AAAUSDT", D("100"), D("1"))
    assert verdict.approved is False
    assert any("дневной убыток" in r for r in verdict.reasons)


def test_drawdown_halts_new_entries():
    manager = RiskManager(LIMITS)
    state = make_state(equity=D("10000"), peak_equity=D("12000"))  # просадка ~16.7%
    verdict = manager.check_new_position(state, "AAAUSDT", D("100"), D("1"))
    assert verdict.approved is False
    assert any("просадка" in r for r in verdict.reasons)


def test_negative_equity_halts_trading():
    manager = RiskManager(LIMITS)
    state = make_state(equity=D("-1"))
    verdict = manager.check_new_position(state, "AAAUSDT", D("100"), D("1"))
    assert verdict.approved is False


def test_zero_notional_is_rejected():
    manager = RiskManager(LIMITS)
    verdict = manager.check_new_position(make_state(), "AAAUSDT", D("0"), D("0"))
    assert verdict.approved is False


def test_limits_cannot_be_changed_at_runtime():
    with pytest.raises(dataclasses.FrozenInstanceError):
        LIMITS.risk_per_trade = D("1")
