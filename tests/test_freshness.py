from datetime import datetime, timedelta, timezone

import pytest

from atlas.market_data.freshness import (
    FreshnessStatus,
    StaleDataError,
    check_freshness,
    require_fresh,
)

NOW = datetime(2026, 12, 24, 12, 0, 0, tzinfo=timezone.utc)
MAX_AGE = timedelta(seconds=5)
SKEW = timedelta(seconds=2)


def test_recent_event_is_fresh():
    assert check_freshness(NOW - timedelta(seconds=1), NOW, MAX_AGE, SKEW) is FreshnessStatus.FRESH


def test_old_event_is_stale():
    assert check_freshness(NOW - timedelta(minutes=10), NOW, MAX_AGE, SKEW) is FreshnessStatus.STALE


def test_yesterday_quote_is_never_treated_as_current():
    yesterday = NOW - timedelta(days=1)
    assert check_freshness(yesterday, NOW, MAX_AGE, SKEW) is FreshnessStatus.STALE


def test_small_clock_skew_is_tolerated():
    assert check_freshness(NOW + timedelta(seconds=1), NOW, MAX_AGE, SKEW) is FreshnessStatus.FRESH


def test_event_from_far_future_is_invalid():
    assert check_freshness(NOW + timedelta(minutes=1), NOW, MAX_AGE, SKEW) is FreshnessStatus.INVALID


def test_naive_datetime_is_rejected():
    naive = datetime(2026, 12, 24, 11, 59, 0)
    with pytest.raises(ValueError):
        check_freshness(naive, NOW, MAX_AGE, SKEW)


def test_stale_data_cannot_drive_a_decision():
    with pytest.raises(StaleDataError):
        require_fresh(FreshnessStatus.STALE)


def test_fresh_data_passes_the_gate():
    require_fresh(FreshnessStatus.FRESH)
