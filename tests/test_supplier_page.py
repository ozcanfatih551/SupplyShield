from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest


def test_supplier_risk_page_shows_component_and_coverage_context():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(entrypoint).run()
    app.switch_page("supplyshield/pages/suppliers.py").run()

    assert not app.exception
    assert any("Supplier risk" in title.value for title in app.title)
    assert any("55% recorded" in item.value for item in app.warning)
    assert any("Observed supplier concentration" in header.value for header in app.subheader)
    assert any("Weight sensitivity" in header.value for header in app.subheader)
    assert len(app.dataframe) == 3
    assert any("synthetic demo value" in item.value for item in app.info)
    assert app.get("download_button")


def test_four_pages_are_registered_and_renderable():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    overview = AppTest.from_file(entrypoint).run()
    assert not overview.exception
    assert any("SupplyShield" in item.value for item in overview.title)
    for page, title in [
        ("supplyshield/pages/climate.py", "Climate intelligence"),
        ("supplyshield/pages/suppliers.py", "Supplier risk"),
        ("supplyshield/pages/scenario.py", "Scenario simulator"),
    ]:
        app = AppTest.from_file(entrypoint).run()
        assert not app.exception
        app.switch_page(page).run()
        assert not app.exception
        assert any(title in item.value for item in app.title)


def _page_with_climate_link(days, unavailable_last=False):
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(entrypoint).run()
    ids = [f"SYN-00{number}" for number in range(1, 7)]
    statuses = ["provisional"] * 5 + (["insufficient_data"] if unavailable_last else ["provisional"])
    app.session_state["climate_link"] = {
        "scores": pd.DataFrame({
            "supplier_id": ids,
            "climate_exposure_score": [0.0] * 5 + ([float("nan")] if unavailable_last else [0.0]),
            "score_status": statuses,
        }),
        "start": "2025-01-01", "end": "2025-12-31", "days": days,
    }
    return app.switch_page("supplyshield/pages/suppliers.py").run()


def test_loaded_weather_changes_the_displayed_risk_and_can_be_switched_off():
    app = _page_with_climate_link(days=365)
    assert not app.exception
    table = app.dataframe[0].value
    # Supplier A: 60.8 with synthetic climate 65; climate 0 removes 0.35 * 65.
    assert table.loc[0, "risk_score"] == 38.0
    assert table.loc[0, "risk_score_with_synthetic_climate"] == 60.8

    app.radio(key="risk_climate_input").set_value("Synthetic demo value").run()
    assert app.dataframe[0].value.loc[0, "risk_score"] == 60.8


def test_short_period_and_missing_supplier_are_reported():
    app = _page_with_climate_link(days=30, unavailable_last=True)
    assert not app.exception
    assert len(app.dataframe[0].value) == 5
    messages = " ".join(item.value for item in app.warning)
    assert "season" in messages
    assert "SYN-006" in messages
