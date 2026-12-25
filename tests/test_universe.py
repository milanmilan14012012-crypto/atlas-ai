from datetime import date
from decimal import Decimal as D

from atlas.universe.instruments import (
    AssetClass,
    EligibilityRules,
    Instrument,
    LiquidityStats,
    TradingStatus,
    eligibility_problems,
)

RULES = EligibilityRules(
    min_quote_volume_24h=D("1000000"),
    max_spread=D("0.002"),
    min_listing_age_days=30,
)
TODAY = date(2026, 12, 24)
GOOD_STATS = LiquidityStats(quote_volume_24h=D("5000000"), spread=D("0.001"))


def make_instrument(**overrides) -> Instrument:
    base = dict(
        symbol="AAAUSDT",
        asset_class=AssetClass.CRYPTO_SPOT,
        venue="example-venue",
        status=TradingStatus.TRADING,
        listed_since=date(2024, 1, 1),
    )
    base.update(overrides)
    return Instrument(**base)


def test_healthy_instrument_is_eligible():
    assert eligibility_problems(make_instrument(), GOOD_STATS, RULES, TODAY) == []


def test_halted_instrument_is_rejected():
    problems = eligibility_problems(
        make_instrument(status=TradingStatus.HALTED), GOOD_STATS, RULES, TODAY
    )
    assert any("статус торгов" in p for p in problems)


def test_stablecoin_is_excluded_from_directional_analysis():
    problems = eligibility_problems(make_instrument(is_stablecoin=True), GOOD_STATS, RULES, TODAY)
    assert any("стейблкоин" in p for p in problems)


def test_new_listing_is_rejected():
    problems = eligibility_problems(
        make_instrument(listed_since=date(2026, 12, 10)), GOOD_STATS, RULES, TODAY
    )
    assert any("слишком новый" in p for p in problems)


def test_unknown_listing_date_is_rejected():
    problems = eligibility_problems(make_instrument(listed_since=None), GOOD_STATS, RULES, TODAY)
    assert any("дата листинга" in p for p in problems)


def test_risk_flags_are_reported():
    problems = eligibility_problems(
        make_instrument(risk_flags=("manipulation_suspected",)), GOOD_STATS, RULES, TODAY
    )
    assert any("manipulation_suspected" in p for p in problems)


def test_low_volume_and_wide_spread_are_rejected():
    thin = LiquidityStats(quote_volume_24h=D("1000"), spread=D("0.01"))
    problems = eligibility_problems(make_instrument(), thin, RULES, TODAY)
    assert any("объём" in p for p in problems)
    assert any("спред" in p for p in problems)


def test_missing_liquidity_data_is_rejected():
    problems = eligibility_problems(make_instrument(), None, RULES, TODAY)
    assert any("ликвидности" in p for p in problems)
