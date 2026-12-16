from datetime import date
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest


def test_climate_page_is_registered_and_renders_without_api_request():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(entrypoint, default_timeout=10).run()
    assert not app.exception

    app.switch_page("supplyshield/pages/climate.py").run()

    assert not app.exception
    assert any("Climate intelligence" in title.value for title in app.title)
    assert app.info


def test_climate_page_renders_full_analysis_with_mocked_weather():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(entrypoint, default_timeout=10).run()
    app.switch_page("supplyshield/pages/climate.py").run()

    def fake_fetch(latitude, longitude, start, end):
        dates = pd.date_range(start, end, freq="D")
        variables = {
            "temperature_2m_mean": (25.0, "°C"),
            "temperature_2m_max": (35.0, "°C"),
            "temperature_2m_min": (15.0, "°C"),
            "precipitation_sum": (1.0, "mm"),
            "et0_fao_evapotranspiration": (4.0, "mm"),
            "soil_moisture_0_to_100cm_mean": (0.2, "m³/m³"),
        }
        return pd.DataFrame([
            {
                "date": day, "variable": variable, "value": value, "unit": unit,
                "source": "Open-Meteo Historical Weather API",
                "dataset": "Open-Meteo Historical Weather API (default model selection)",
                "requested_latitude": latitude, "requested_longitude": longitude,
                "grid_latitude": latitude, "grid_longitude": longitude,
                "start_date": start, "end_date": end,
                "retrieved_at_utc": "2026-01-01T00:00:00+00:00",
                "data_status": "PUBLIC_REANALYSIS_PROXY", "quality_status": "ok",
            }
            for day in dates for variable, (value, unit) in variables.items()
        ])

    with patch("supplyshield.data_sources.open_meteo.fetch_historical_weather", side_effect=fake_fetch):
        app.date_input(key="climate_date_range").set_value((date(2020, 1, 5), date(2020, 1, 8)))
        app.form_submit_button[0].click().run(timeout=10)

    assert not app.exception
    assert any("Seasonal summaries" in header.value for header in app.subheader)
    assert any("Supplier climate exposure summary" in header.value for header in app.subheader)
    assert app.get("deck_gl_json_chart")

    app.switch_page("supplyshield/pages/suppliers.py").run()
    assert not app.exception
    # Every mocked day is hot and dry, so calculated exposure is 100 for all suppliers.
    assert app.dataframe[0].value["climate_score"].eq(100).all()


def test_climate_page_rejects_period_that_exceeds_request_budget():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(entrypoint, default_timeout=10).run()
    app.switch_page("supplyshield/pages/climate.py").run()

    with patch(
        "supplyshield.pages.climate._fetch_weather_cached",
        side_effect=AssertionError("API fetch must not run for an over-limit range"),
    ) as fetch:
        app.date_input(key="climate_date_range").set_value(
            (date(2000, 1, 1), date(2010, 1, 1))
        )
        app.form_submit_button[0].click().run(timeout=10)

    assert not app.exception
    assert any("must total no more than" in error.value for error in app.error)
    fetch.assert_not_called()
