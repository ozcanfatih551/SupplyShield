import pandas as pd
import pytest

from supplyshield.analytics.risk_engine import calculate_supplier_risk


def sample():
    return pd.DataFrame([{
        "supplier_name": "Synthetic A", "climate_score": 80,
        "concentration_score": 60, "lead_time_score": 40,
        "substitution_difficulty_score": 20,
    }])

def test_weighted_score():
    result = calculate_supplier_risk(sample())
    assert result.loc[0, "risk_score"] == pytest.approx(55.0)

def test_weights_must_sum_to_one():
    with pytest.raises(ValueError):
        calculate_supplier_risk(sample(), {"climate_score": 0.5})

def test_missing_values_are_rejected():
    data = sample()
    data.loc[0, "climate_score"] = None
    with pytest.raises(ValueError):
        calculate_supplier_risk(data)
