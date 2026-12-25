"""Сверка цены между независимыми источниками.

Если два источника расходятся сильнее допустимого, сигнал не создаётся,
пока расхождение не объяснено. Так система защищена от ошибки одного провайдера.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum


class Agreement(Enum):
    AGREE = "agree"                # источники согласованы
    DIVERGENT = "divergent"        # расхождение больше допустимого, сигнал запрещён
    INSUFFICIENT = "insufficient"  # источников меньше двух, подтвердить нельзя


@dataclass(frozen=True)
class AgreementResult:
    status: Agreement
    spread: Decimal | None  # относительное расхождение (max - min) / min
    reason: str


def check_price_agreement(prices: Mapping[str, Decimal], max_spread: Decimal) -> AgreementResult:
    """prices: название источника -> цена."""
    for source, price in prices.items():
        if price <= 0:
            return AgreementResult(Agreement.DIVERGENT, None, f"некорректная цена у {source}: {price}")

    if len(prices) < 2:
        return AgreementResult(Agreement.INSUFFICIENT, None, "нужно минимум два независимых источника")

    low = min(prices.values())
    high = max(prices.values())
    spread = (high - low) / low

    if spread > max_spread:
        return AgreementResult(
            Agreement.DIVERGENT,
            spread,
            f"расхождение {float(spread):.2%} больше допустимого {float(max_spread):.2%}",
        )
    return AgreementResult(Agreement.AGREE, spread, "источники согласованы")
