"""Настройки системы.

Все объекты неизменяемые (frozen=True): ни одна часть системы, включая стратегию,
не может изменить лимиты риска во время работы.

Значения по умолчанию — стартовые предположения, а не оптимум.
Их нужно подбирать и проверять на истории и на paper-торговле.
"""

from dataclasses import dataclass, field
from datetime import timedelta
from decimal import Decimal


@dataclass(frozen=True)
class RiskLimits:
    """Лимиты виртуального портфеля. Обязательны для любого нового входа."""

    risk_per_trade: Decimal = Decimal("0.005")     # риск на сделку: 0.5% капитала
    max_asset_exposure: Decimal = Decimal("0.20")  # в одном активе не больше 20% капитала
    max_total_exposure: Decimal = Decimal("1.00")  # сумма номиналов не больше капитала (без плеча)
    max_open_positions: int = 5
    max_daily_loss: Decimal = Decimal("0.02")      # дневной убыток 2%: новые входы запрещены
    max_drawdown: Decimal = Decimal("0.10")        # просадка 10% от пика: стоп до ручного разбора


@dataclass(frozen=True)
class FreshnessLimits:
    """Максимальный возраст данных. Устаревшие данные не используются для решений."""

    trade_max_age: timedelta = timedelta(seconds=5)
    candle_max_age: timedelta = timedelta(minutes=2)
    max_clock_skew: timedelta = timedelta(seconds=2)  # допустимое «опережение» времени события


@dataclass(frozen=True)
class CrossSourceLimits:
    """Допустимое расхождение цены между независимыми источниками."""

    max_price_spread: Decimal = Decimal("0.003")  # 0.3%


@dataclass(frozen=True)
class UniverseLimits:
    """Минимальные требования: без них инструмент не идёт в углублённый анализ."""

    min_quote_volume_24h: Decimal = Decimal("1000000")  # в котируемой валюте, например USDT
    max_spread: Decimal = Decimal("0.002")              # 0.2%
    min_listing_age_days: int = 30


@dataclass(frozen=True)
class Settings:
    risk: RiskLimits = field(default_factory=RiskLimits)
    freshness: FreshnessLimits = field(default_factory=FreshnessLimits)
    cross_source: CrossSourceLimits = field(default_factory=CrossSourceLimits)
    universe: UniverseLimits = field(default_factory=UniverseLimits)
    starting_virtual_capital: Decimal = Decimal("10000")  # виртуальные единицы, не деньги
