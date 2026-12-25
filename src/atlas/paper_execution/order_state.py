"""Жизненный цикл виртуального ордера.

Допустимые переходы:
  NEW -> SUBMITTED -> ACKNOWLEDGED -> PARTIALLY_FILLED -> FILLED
  ACKNOWLEDGED или PARTIALLY_FILLED -> CANCELLED
  SUBMITTED -> REJECTED

Всё остальное запрещено: нельзя исполнить отменённый ордер, отправить один
и тот же ордер дважды или исполнить больше заказанного.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum


class Side(Enum):
    BUY = "buy"
    SELL = "sell"


class OrderState(Enum):
    NEW = "new"
    SUBMITTED = "submitted"
    ACKNOWLEDGED = "acknowledged"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


_ALLOWED: dict[OrderState, frozenset[OrderState]] = {
    OrderState.NEW: frozenset({OrderState.SUBMITTED}),
    OrderState.SUBMITTED: frozenset({OrderState.ACKNOWLEDGED, OrderState.REJECTED}),
    OrderState.ACKNOWLEDGED: frozenset(
        {OrderState.PARTIALLY_FILLED, OrderState.FILLED, OrderState.CANCELLED}
    ),
    OrderState.PARTIALLY_FILLED: frozenset(
        {OrderState.PARTIALLY_FILLED, OrderState.FILLED, OrderState.CANCELLED}
    ),
    OrderState.FILLED: frozenset(),
    OrderState.CANCELLED: frozenset(),
    OrderState.REJECTED: frozenset(),
}


class InvalidTransition(RuntimeError):
    """Запрещённый переход состояния ордера."""


@dataclass
class VirtualOrder:
    order_id: str
    symbol: str
    side: Side
    quantity: Decimal
    state: OrderState = OrderState.NEW
    filled_quantity: Decimal = Decimal("0")
    history: list[OrderState] = field(default_factory=lambda: [OrderState.NEW])

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("количество ордера должно быть положительным")

    def _move(self, target: OrderState) -> None:
        if target not in _ALLOWED[self.state]:
            raise InvalidTransition(
                f"{self.order_id}: переход {self.state.value} -> {target.value} запрещён"
            )
        self.state = target
        self.history.append(target)

    def submit(self) -> None:
        self._move(OrderState.SUBMITTED)

    def acknowledge(self) -> None:
        self._move(OrderState.ACKNOWLEDGED)

    def reject(self) -> None:
        self._move(OrderState.REJECTED)

    def cancel(self) -> None:
        self._move(OrderState.CANCELLED)

    def apply_fill(self, quantity: Decimal) -> None:
        if quantity <= 0:
            raise ValueError("объём исполнения должен быть положительным")
        new_filled = self.filled_quantity + quantity
        if new_filled > self.quantity:
            raise ValueError("исполнено больше, чем заказано")
        target = OrderState.FILLED if new_filled == self.quantity else OrderState.PARTIALLY_FILLED
        self._move(target)
        self.filled_quantity = new_filled
