"""A daily allowance for Open-Meteo requests, shared by every visitor."""

from collections.abc import Callable
from datetime import UTC, date, datetime
from threading import Lock

# Open-Meteo's free tier allows 5,000 calls per hour and 10,000 per day.
# Staying below the hourly figure for the whole day satisfies both.
DAILY_CALL_LIMIT = 4_800


class DailyLimitReached(RuntimeError):
    """Raised when a request would exceed today's shared allowance."""


def estimate_api_calls(start_date: str, end_date: str) -> float:
    """Estimate how many calls Open-Meteo counts for one location.

    Requests longer than two weeks count as several calls. The provider gives
    no formula, only an example: four weeks count as three calls. This scales
    from that example, which is the more cautious reading.
    """
    days = (date.fromisoformat(end_date) - date.fromisoformat(start_date)).days + 1
    return 1.0 if days <= 14 else days / 28 * 3


class DailyRequestBudget:
    """Count estimated calls per UTC day; safe to use from several threads.

    The count lives in memory, so it restarts at zero when the app restarts.
    """

    def __init__(self, limit: float, now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> None:
        self._limit = limit
        self._now = now
        self._lock = Lock()
        self._day = now().date()
        self._used = 0.0

    def spend(self, calls: float) -> None:
        """Reserve calls, or raise without charging when they do not fit."""
        with self._lock:
            today = self._now().date()
            if today != self._day:
                self._day, self._used = today, 0.0
            if self._used + calls > self._limit:
                raise DailyLimitReached
            self._used += calls


# Module level on purpose: Streamlit re-runs page scripts but keeps imported
# modules, so all visitors share this one object.
CLIMATE_BUDGET = DailyRequestBudget(DAILY_CALL_LIMIT)
