"""Модель исполнения виртуальных ордеров по стакану.

Рыночный ордер забирает реальную ликвидность уровень за уровнем.
Если её не хватает, исполняется только часть ордера, как и в реальности.

Лимитный ордер исполняется консервативно: только если сделка прошла
строго за его цену. Сделка ровно по цене лимита не считается исполнением,
потому что в очереди на этом уровне мы могли не дойти до исполнения.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from atlas.paper_execution.order_state import Side


@dataclass(frozen=True)
class Level:
    price: Decimal
    quantity: Decimal


@dataclass(frozen=True)
class FillResult:
    filled_quantity: Decimal
    unfilled_quantity: Decimal
    notional: Decimal              # сумма сделки в котируемой валюте
    average_price: Decimal | None  # None, если ничего не исполнено


def simulate_market_fill(book_side: Sequence[Level], quantity: Decimal) -> FillResult:
    """Имитирует рыночный ордер.

    book_side — уровни стакана «лучший первый»:
    для покупки это аски по возрастанию цены, для продажи — биды по убыванию.
    """
    if quantity <= 0:
        raise ValueError("количество должно быть положительным")

    remaining = quantity
    filled = Decimal("0")
    notional = Decimal("0")

    for level in book_side:
        if remaining <= 0:
            break
        take = min(remaining, level.quantity)
        filled += take
        notional += take * level.price
        remaining -= take

    average = notional / filled if filled > 0 else None
    return FillResult(filled, remaining, notional, average)


def limit_order_can_fill(side: Side, limit_price: Decimal, trade_price: Decimal) -> bool:
    """Консервативная проверка: исполняется ли лимитный ордер по сделке на рынке."""
    if side is Side.BUY:
        return trade_price < limit_price
    return trade_price > limit_price
