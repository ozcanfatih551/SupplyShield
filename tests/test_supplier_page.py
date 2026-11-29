from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_supplier_risk_page_shows_component_and_coverage_context():
    entrypoint = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(entrypoint).run()
    app.switch_page("supplyshield/pages/suppliers.py").run()

    assert not app.exception
    assert any("Supplier risk" in title.value for title in app.title)
    assert any("55% recorded" in item.value for item in app.warning)
    assert any("Observed supplier concentration" in header.value for header in app.subheader)
    assert len(app.dataframe) == 2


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
