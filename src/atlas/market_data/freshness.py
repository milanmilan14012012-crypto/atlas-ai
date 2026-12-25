"""Контроль свежести данных.

Правило системы: если данные устарели или их время некорректно,
на них не принимается ни одного решения. Вчерашняя котировка
никогда не выдаётся за текущую.
"""

from datetime import datetime, timedelta
from enum import Enum


class FreshnessStatus(Enum):
    FRESH = "fresh"      # данные можно использовать
    STALE = "stale"      # данные устарели
    INVALID = "invalid"  # время события некорректно (например, far future)


class StaleDataError(RuntimeError):
    """Поднимается, когда пытаются принять решение на непригодных данных."""


def _require_timezone(value: datetime, name: str) -> None:
    # Наивное время (без часового пояса) легко перепутать с локальным, поэтому запрещаем
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} должен содержать часовой пояс (лучше UTC)")


def check_freshness(
    event_time: datetime,
    now: datetime,
    max_age: timedelta,
    max_clock_skew: timedelta,
) -> FreshnessStatus:
    """Определяет, пригодно ли событие для решения.

    event_time — время события по данным источника.
    now — текущее время системы.
    max_clock_skew — насколько событие может «опережать» наши часы.
    Небольшой сдвиг часов допустим, большой — признак проблемы.
    """
    _require_timezone(event_time, "event_time")
    _require_timezone(now, "now")

    if event_time - now > max_clock_skew:
        return FreshnessStatus.INVALID
    if now - event_time > max_age:
        return FreshnessStatus.STALE
    return FreshnessStatus.FRESH


def require_fresh(status: FreshnessStatus) -> None:
    """Бросает исключение, если данные нельзя использовать для решения."""
    if status is not FreshnessStatus.FRESH:
        raise StaleDataError(f"данные непригодны для решения: {status.value}")
