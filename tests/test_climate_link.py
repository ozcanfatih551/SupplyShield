import pandas as pd
import pytest

from supplyshield.analytics.climate_link import apply_climate_exposure
from supplyshield.analytics.risk_engine import calculate_supplier_risk


def suppliers():
    return pd.DataFrame({
        "supplier_id": ["A", "B"], "climate_score": [80, 20],
        "concentration_score": [60, 60], "lead_time_score": [40, 40],
        "substitution_difficulty_score": [20, 20],
    })


def exposure(scores=(40.0, 90.0), statuses=("provisional", "provisional")):
    return pd.DataFrame({
        "supplier_id": ["A", "B"], "climate_exposure_score": scores, "score_status": statuses,
    })


def test_exposure_replaces_climate_input_and_changes_risk():
    source = suppliers()
    linked, unavailable = apply_climate_exposure(source, exposure())
    assert unavailable == []
    assert linked["climate_score"].tolist() == [40, 90]
    assert linked["synthetic_climate_score"].tolist() == [80, 20]
    # 0.25*60 + 0.20*40 + 0.20*20 = 27, plus 0.35 * climate.
    assert calculate_supplier_risk(linked)["risk_score"].tolist() == pytest.approx([41.0, 58.5])
    assert source["climate_score"].tolist() == [80, 20]


def test_scores_are_matched_by_id_not_row_order():
    linked, _ = apply_climate_exposure(suppliers(), exposure().iloc[::-1])
    assert linked.set_index("supplier_id")["climate_score"].to_dict() == {"A": 40, "B": 90}


@pytest.mark.parametrize("bad", [
    exposure(scores=(40.0, float("nan")), statuses=("provisional", "insufficient_data")),
    exposure().iloc[:1],
    exposure(scores=(40.0, 140.0)),
])
def test_unusable_exposure_is_reported_and_never_filled(bad):
    linked, unavailable = apply_climate_exposure(suppliers(), bad)
    assert linked["supplier_id"].tolist() == ["A"]
    assert unavailable == ["B"]


def test_missing_columns_and_duplicates_are_rejected():
    with pytest.raises(ValueError, match="climate exposure columns"):
        apply_climate_exposure(suppliers(), exposure().drop(columns="score_status"))
    with pytest.raises(ValueError, match="unique"):
        apply_climate_exposure(suppliers(), pd.concat([exposure(), exposure()]))
