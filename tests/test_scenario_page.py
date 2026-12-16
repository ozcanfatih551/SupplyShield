from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_scenario_page_is_registered_and_has_no_results_before_run():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(entrypoint).run()
    assert not app.exception
    app.switch_page("supplyshield/pages/scenario.py").run()
    assert not app.exception
    assert any("Scenario simulator" in title.value for title in app.title)
    assert app.button[0].label == "Run simulation"
    assert any("run the simulation" in item.value.lower() for item in app.info)


def test_scenario_page_runs_simulation_without_external_data():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(entrypoint).run()
    app.switch_page("supplyshield/pages/scenario.py").run()
    app.button[0].click().run()
    assert not app.exception
    assert any(
        "Baseline and scenario comparison" in header.value for header in app.subheader
    )
    assert any(
        "Observed supplier concentration" in header.value for header in app.subheader
    )
    assert app.dataframe


def test_unrecorded_demand_is_not_reported_as_a_shortfall():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(entrypoint).run()
    app.switch_page("supplyshield/pages/scenario.py").run()
    app.button[0].click().run()
    metrics = {item.label: item.value for item in app.metric}
    assert metrics["Baseline shortfall"] == "0.0"
    assert any("45.0 units" in item.value for item in app.caption)
    assert app.get("download_button")
