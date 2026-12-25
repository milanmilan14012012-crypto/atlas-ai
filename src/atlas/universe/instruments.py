"""Реестр инструментов и правила допуска к углублённому анализу.

Найденный инструмент — это ещё не торговая возможность.
Инструмент допускается к анализу только при прохождении всех правил.
Причины отказа возвращаются списком: их видно в интерфейсе и в журнале.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum


class AssetClass(Enum):
    CRYPTO_SPOT = "crypto_spot"
    CRYPTO_PERP = "crypto_perp"
    STOCK = "stock"
    FUTURE = "future"


class TradingStatus(Enum):
    TRADING = "trading"
    HALTED = "halted"
    DELISTED = "delisted"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Instrument:
    symbol: str
    asset_class: AssetClass
    venue: str
    status: TradingStatus
    listed_since: date | None
    is_stablecoin: bool = False
    # Например: "delisting_announced", "manipulation_suspected", "venue_restriction"
    risk_flags: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class LiquidityStats:
    quote_volume_24h: Decimal  # объём за сутки в котируемой валюте
    spread: Decimal            # относительный спред: 0.001 означает 0.1%


@dataclass(frozen=True)
class EligibilityRules:
    min_quote_volume_24h: Decimal
    max_spread: Decimal
    min_listing_age_days: int


def eligibility_problems(
    instrument: Instrument,
    stats: LiquidityStats | None,
    rules: EligibilityRules,
    today: date,
) -> list[str]:
    """Список причин отказа. Пустой список означает, что инструмент допущен."""
    problems: list[str] = []

    if instrument.status is not TradingStatus.TRADING:
        problems.append(f"статус торгов: {instrument.status.value}")
    if instrument.is_stablecoin:
        problems.append("стейблкоин: направленный анализ к нему не применяется")
    if instrument.risk_flags:
        problems.append("риск-флаги: " + ", ".join(instrument.risk_flags))

    if instrument.listed_since is None:
        problems.append("неизвестна дата листинга")
    elif (today - instrument.listed_since).days < rules.min_listing_age_days:
        problems.append("инструмент слишком новый для статистики")

    if stats is None:
        problems.append("нет данных о ликвидности")
    else:
        if stats.quote_volume_24h < rules.min_quote_volume_24h:
            problems.append("низкий объём торгов")
        if stats.spread > rules.max_spread:
            problems.append("широкий спред")

    return problems
