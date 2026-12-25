from decimal import Decimal as D

import pytest

from atlas.paper_execution.order_state import InvalidTransition, OrderState, Side, VirtualOrder


def new_order(quantity: str = "10") -> VirtualOrder:
    return VirtualOrder(order_id="ord-1", symbol="AAAUSDT", side=Side.BUY, quantity=D(quantity))


def test_full_lifecycle_to_filled():
    order = new_order("10")
    order.submit()
    order.acknowledge()
    order.apply_fill(D("10"))
    assert order.state is OrderState.FILLED
    assert order.history == [
        OrderState.NEW,
        OrderState.SUBMITTED,
        OrderState.ACKNOWLEDGED,
        OrderState.FILLED,
    ]


def test_partial_fill_then_full_fill():
    order = new_order("10")
    order.submit()
    order.acknowledge()
    order.apply_fill(D("4"))
    assert order.state is OrderState.PARTIALLY_FILLED
    order.apply_fill(D("6"))
    assert order.state is OrderState.FILLED
    assert order.filled_quantity == D("10")


def test_cannot_fill_before_acknowledgement():
    order = new_order()
    order.submit()
    with pytest.raises(InvalidTransition):
        order.apply_fill(D("1"))


def test_same_order_cannot_be_submitted_twice():
    order = new_order()
    order.submit()
    with pytest.raises(InvalidTransition):
        order.submit()


def test_cancelled_order_cannot_be_filled():
    order = new_order()
    order.submit()
    order.acknowledge()
    order.cancel()
    with pytest.raises(InvalidTransition):
        order.apply_fill(D("1"))


def test_rejected_is_terminal():
    order = new_order()
    order.submit()
    order.reject()
    with pytest.raises(InvalidTransition):
        order.acknowledge()


def test_overfill_is_refused():
    order = new_order("10")
    order.submit()
    order.acknowledge()
    with pytest.raises(ValueError):
        order.apply_fill(D("11"))


def test_cancel_after_partial_fill_keeps_the_executed_part():
    order = new_order("10")
    order.submit()
    order.acknowledge()
    order.apply_fill(D("4"))
    order.cancel()
    assert order.state is OrderState.CANCELLED
    assert order.filled_quantity == D("4")


def test_zero_quantity_order_is_refused():
    with pytest.raises(ValueError):
        new_order("0")


def test_full_fill_before_acknowledgement_is_refused():
    # Полное исполнение без подтверждения биржи/симулятора — ошибка, а не «быстрый» сценарий
    order = new_order("10")
    order.submit()
    with pytest.raises(InvalidTransition):
        order.apply_fill(D("10"))
