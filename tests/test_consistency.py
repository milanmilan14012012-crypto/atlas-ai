from decimal import Decimal as D

from atlas.market_data.consistency import Agreement, check_price_agreement

MAX_SPREAD = D("0.003")


def test_sources_within_tolerance_agree():
    result = check_price_agreement({"binance": D("100.00"), "kraken": D("100.10")}, MAX_SPREAD)
    assert result.status is Agreement.AGREE


def test_divergent_sources_block_the_signal():
    result = check_price_agreement({"binance": D("100.00"), "kraken": D("101.00")}, MAX_SPREAD)
    assert result.status is Agreement.DIVERGENT


def test_single_source_cannot_be_confirmed():
    result = check_price_agreement({"binance": D("100.00")}, MAX_SPREAD)
    assert result.status is Agreement.INSUFFICIENT


def test_no_sources_is_insufficient():
    assert check_price_agreement({}, MAX_SPREAD).status is Agreement.INSUFFICIENT


def test_non_positive_price_is_treated_as_divergent():
    result = check_price_agreement({"binance": D("0"), "kraken": D("100")}, MAX_SPREAD)
    assert result.status is Agreement.DIVERGENT
