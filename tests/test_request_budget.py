from datetime import UTC, date, datetime
from pathlib import Path
from threading import Barrier, Thread
from unittest.mock import patch

import pytest
import requests
from streamlit.testing.v1 import AppTest

from supplyshield.data_sources import request_budget
from supplyshield.data_sources.request_budget import (
    DailyLimitReached,
    DailyRequestBudget,
    estimate_api_calls,
)

DAY_ONE = datetime(2026, 1, 1, 23, 59, tzinfo=UTC)
DAY_TWO = datetime(2026, 1, 2, 0, 0, tzinfo=UTC)


def test_short_request_costs_one_call_and_long_request_costs_more():
    assert estimate_api_calls("2025-01-01", "2025-01-02") == 1
    # Open-Meteo's own example: four weeks of data count as three calls.
    assert estimate_api_calls("2025-01-01", "2025-01-28") == 3


def test_budget_refuses_a_request_that_would_exceed_the_limit():
    budget = DailyRequestBudget(10, now=lambda: DAY_ONE)
    budget.spend(7)
    with pytest.raises(DailyLimitReached):
        budget.spend(4)
    # A refused request is not charged, so one that fits still succeeds.
    budget.spend(3)


def test_budget_resets_at_midnight_utc():
    clock = [DAY_ONE]
    budget = DailyRequestBudget(10, now=lambda: clock[0])
    budget.spend(10)
    clock[0] = DAY_TWO
    budget.spend(10)


def test_budget_holds_when_visitors_load_at_the_same_time():
    budget = DailyRequestBudget(5, now=lambda: DAY_ONE)
    barrier = Barrier(20)
    accepted = []

    def visit():
        barrier.wait()
        try:
            budget.spend(1)
            accepted.append(1)
        except DailyLimitReached:
            pass

    threads = [Thread(target=visit) for _ in range(20)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(accepted) == 5


def test_climate_page_stops_at_the_limit_and_other_pages_still_work():
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=10).run()
    app.switch_page("supplyshield/pages/climate.py").run()

    with (
        patch.object(request_budget, "CLIMATE_BUDGET", DailyRequestBudget(0)),
        patch("supplyshield.data_sources.open_meteo.requests.get") as get,
    ):
        app.form_submit_button[0].click().run()

    get.assert_not_called()
    assert not app.exception
    assert any("daily limit" in warning.value for warning in app.warning)

    for page in ("suppliers", "scenario"):
        app.switch_page(f"supplyshield/pages/{page}.py").run()
        assert not app.exception


def test_two_visitors_share_one_budget():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"

    def load(day):
        visitor = AppTest.from_file(entrypoint, default_timeout=10).run()
        visitor.switch_page("supplyshield/pages/climate.py").run()
        visitor.date_input(key="climate_date_range").set_value((date(2019, 3, day), date(2019, 3, day)))
        visitor.form_submit_button[0].click().run()
        assert not visitor.exception
        return any("daily limit" in warning.value for warning in visitor.warning)

    # Six supplier locations at one call each: enough for one visitor only.
    with (
        patch.object(request_budget, "CLIMATE_BUDGET", DailyRequestBudget(6)),
        patch(
            "supplyshield.data_sources.open_meteo.requests.get",
            side_effect=requests.ConnectionError,
        ) as get,
    ):
        assert load(5) is False
        assert load(20) is True
    assert get.call_count == 6
