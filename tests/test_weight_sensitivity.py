import pandas as pd
import pytest

from supplyshield.analytics.risk_engine import DEFAULT_WEIGHTS
from supplyshield.analytics.weight_sensitivity import (
    build_weight_scenarios,
    calculate_weight_sensitivity,
)


def suppliers(a, b):
    return pd.DataFrame([a, b], columns=list(DEFAULT_WEIGHTS)).assign(supplier_id=["A", "B"])


def test_scenarios_sum_to_one_and_move_only_the_target_by_the_shift():
    scenarios = build_weight_scenarios(0.10)
    assert len(scenarios) == 9
    for weights in scenarios.values():
        assert sum(weights.values()) == pytest.approx(1.0)
        assert min(weights.values()) >= 0
    raised = scenarios["climate_score_up"]
    assert raised["climate_score"] == pytest.approx(0.45)
    assert raised["concentration_score"] == pytest.approx(0.25 * 0.55 / 0.65)


def test_equal_components_do_not_depend_on_weights():
    result = calculate_weight_sensitivity(suppliers([60] * 4, [20] * 4))
    assert result["lowest_score"].tolist() == result["highest_score"].tolist() == [60, 20]
    assert result["level_is_stable"].all()


def test_rank_and_level_changes_are_detected():
    # Defaults: A = 35.0, B = 34.0. Lower climate weight puts B first and A below 30.
    result = calculate_weight_sensitivity(suppliers([100, 0, 0, 0], [34] * 4)).set_index("supplier_id")
    assert result.loc["A", "rank"] == 1
    assert result.loc["A", "lowest_risk_rank"] == 2
    assert result.loc["A", "lowest_score"] == pytest.approx(25.0)
    assert result.loc["A", "highest_score"] == pytest.approx(45.0)
    assert not result.loc["A", "level_is_stable"]
    assert result.loc["B", "level_is_stable"]


@pytest.mark.parametrize("shift", [0, -0.1, 0.21, float("nan")])
def test_invalid_shift_is_rejected(shift):
    with pytest.raises(ValueError, match="shift"):
        build_weight_scenarios(shift)
