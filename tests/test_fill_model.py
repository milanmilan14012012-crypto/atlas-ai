from decimal import Decimal as D

import pytest

from atlas.paper_execution.fill_model import Level, limit_order_can_fill, simulate_market_fill
from atlas.paper_execution.order_state import Side

ASKS = [
    Level(price=D("100"), quantity=D("2")),
    Level(price=D("101"), quantity=D("3")),
    Level(price=D("102"), quantity=D("5")),
]


def test_market_buy_walks_the_book_level_by_level():
    result = simulate_market_fill(ASKS, D("4"))  # 2 по 100 и 2 по 101
    assert result.filled_quantity == D("4")
    assert result.unfilled_quantity == D("0")
    assert result.notional == D("402")
    assert result.average_price == D("100.5")


def test_insufficient_liquidity_leads_to_partial_fill():
    result = simulate_market_fill(ASKS, D("100"))
    assert result.filled_quantity == D("10")
    assert result.unfilled_quantity == D("90")


def test_empty_book_fills_nothing_and_has_no_average_price():
    result = simulate_market_fill([], D("1"))
    assert result.filled_quantity == D("0")
    assert result.average_price is None


def test_non_positive_quantity_is_refused():
    with pytest.raises(ValueError):
        simulate_market_fill(ASKS, D("0"))


def test_limit_buy_fills_only_strictly_below_the_limit():
    assert limit_order_can_fill(Side.BUY, D("100"), D("99.9")) is True
    assert limit_order_can_fill(Side.BUY, D("100"), D("100")) is False


def test_limit_sell_fills_only_strictly_above_the_limit():
    assert limit_order_can_fill(Side.SELL, D("100"), D("100.1")) is True
    assert limit_order_can_fill(Side.SELL, D("100"), D("100")) is False
