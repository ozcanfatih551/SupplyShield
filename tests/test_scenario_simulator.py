import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from supplyshield.analytics.scenario_simulator import simulate_supplier_scenario
from supplyshield.data_sources.open_meteo import load_synthetic_suppliers


@pytest.fixture
def suppliers():
    return load_synthetic_suppliers()


def run(suppliers, scenario_type="capacity_loss", affected="SYN-001", **kwargs):
    return simulate_supplier_scenario(
        suppliers, "Potato", scenario_type, affected, **kwargs
    )


def test_partial_coverage_is_not_redistributed_and_full_hhi_is_unavailable(suppliers):
    result = run(suppliers, capacity_loss_pct=0)
    assert result["recorded_share_total_pct"] == 55
    assert result["baseline"]["modeled_demand_units"] == 55
    assert result["baseline"]["unmodeled_demand_units"] == 45
    assert result["baseline"]["delivered_units"] == 55
    assert pd.isna(result["baseline"]["full_portfolio_hhi"])
    assert (
        result["full_portfolio_hhi_status"] == "unavailable_scope_and_basis_unresolved"
    )


def test_capacity_loss_and_transfer_respect_alternative_headroom(suppliers):
    result = run(suppliers, capacity_loss_pct=100, alternative_supplier_id="SYN-002")
    assert result["requested_transfer_units"] == 35
    assert result["transferred_units"] == 35
    assert result["scenario"]["delivered_units"] == 55
    assert result["scenario"]["unmodeled_demand_units"] == 45

    constrained = suppliers.copy()
    constrained.loc[constrained.supplier_id.eq("SYN-002"), "capacity_index"] = 40
    result = run(constrained, "supplier_disabled", alternative_supplier_id="SYN-002")
    assert result["transferred_units"] == 20
    assert result["scenario"]["delivered_units"] == 40
    assert result["scenario"]["modeled_unmet_demand_units"] == 15


def test_switch_moves_allocation_but_delivery_is_capacity_limited(suppliers):
    result = run(suppliers, "supplier_switch", alternative_supplier_id="SYN-002")
    assert result["requested_transfer_units"] == 35
    assert result["transferred_units"] == 35
    assert result["scenario"]["delivered_units"] == 55
    details = result["supplier_details"].set_index("supplier_id")
    assert details.loc["SYN-001", "scenario_allocated_units"] == 0
    assert details.loc["SYN-002", "scenario_allocated_units"] == 55


def test_observed_hhi_cr1_cr3_are_percentage_point_metrics(suppliers):
    result = run(suppliers, capacity_loss_pct=0)
    assert result["baseline"]["observed_hhi"] == pytest.approx(35**2 + 20**2)
    assert result["baseline"]["observed_cr1_pct"] == 35
    assert result["baseline"]["observed_cr3_pct"] == 55
    assert result["baseline"]["observed_supplier_count"] == 2


def test_three_supplier_observed_concentration_and_ties_are_deterministic(suppliers):
    extra = suppliers.loc[suppliers.supplier_id.eq("SYN-002")].copy()
    extra["supplier_id"] = "SYN-003"
    extra["supplier_name"] = "Synthetic third supplier"
    extra["procurement_share_pct"] = 20
    extra["capacity_index"] = 100
    extra["lead_time_days"] = 3
    data = pd.concat([suppliers, extra], ignore_index=True)
    result = simulate_supplier_scenario(
        data, "Potato", "capacity_loss", "SYN-001", capacity_loss_pct=0
    )
    assert result["baseline"]["observed_hhi"] == pytest.approx(35**2 + 20**2 + 20**2)
    assert result["baseline"]["observed_cr3_pct"] == 75
    assert result["supplier_details"]["supplier_id"].tolist() == [
        "SYN-001",
        "SYN-002",
        "SYN-003",
    ]


def test_full_coverage_and_verified_basis_still_not_claimed_by_scenario(suppliers):
    data = suppliers.loc[suppliers.commodity.eq("Potato")].copy()
    data["procurement_share_pct"] = [60, 40]
    data["capacity_index"] = 100
    result = run(data, demand_units=100, capacity_loss_pct=0)
    assert result["baseline"]["delivered_units"] == 100
    assert result["baseline"]["unmet_demand_units"] == 0
    assert result["baseline"]["weighted_avg_lead_time_days"] == pytest.approx(3.6)
    assert pd.isna(result["baseline"]["full_portfolio_hhi"])


def test_zero_share_and_zero_capacity_boundaries(suppliers):
    data = suppliers.loc[suppliers.commodity.eq("Potato")].copy()
    data.loc[data.supplier_id.eq("SYN-001"), "procurement_share_pct"] = 0
    data.loc[data.supplier_id.eq("SYN-002"), "procurement_share_pct"] = 0
    result = run(data, capacity_loss_pct=100)
    assert result["baseline"]["delivered_units"] == 0
    assert (
        result["baseline"]["weighted_avg_lead_time_days"]
        != result["baseline"]["weighted_avg_lead_time_days"]
    )
    assert result["baseline"]["observed_hhi"] == 0
    assert result["baseline"]["observed_cr1_pct"] == 0


@pytest.mark.parametrize("bad_share", [-1, 101, float("inf"), "unknown", None])
def test_invalid_shares_are_rejected(suppliers, bad_share):
    data = suppliers.copy()
    data["procurement_share_pct"] = data["procurement_share_pct"].astype(object)
    data.loc[data.supplier_id.eq("SYN-001"), "procurement_share_pct"] = bad_share
    with pytest.raises(ValueError):
        run(data)


def test_missing_or_duplicate_supplier_records_are_rejected(suppliers):
    with pytest.raises(ValueError, match="Missing scenario columns"):
        run(suppliers.drop(columns="supplier_id"))
    duplicated = pd.concat([suppliers, suppliers.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError):
        run(duplicated)


@pytest.mark.parametrize("demand", [0, -1, float("inf"), "not a number"])
def test_invalid_scenario_demand_is_rejected(suppliers, demand):
    with pytest.raises(ValueError):
        run(suppliers, demand_units=demand)


def test_invalid_capacity_and_lead_time_are_rejected(suppliers):
    for column, value in [
        ("capacity_index", -1),
        ("capacity_index", 101),
        ("lead_time_days", -1),
        ("lead_time_days", float("inf")),
    ]:
        data = suppliers.copy()
        data[column] = data[column].astype(object)
        data.loc[data.supplier_id.eq("SYN-001"), column] = value
        with pytest.raises(ValueError):
            run(data)


def test_transfer_requires_valid_alternative(suppliers):
    with pytest.raises(ValueError, match="compatible alternative"):
        run(suppliers, "supplier_switch")
    with pytest.raises(ValueError, match="differ"):
        run(suppliers, alternative_supplier_id="SYN-001")
    with pytest.raises(ValueError, match="selected commodity"):
        run(suppliers, alternative_supplier_id="SYN-003")


def test_simulation_does_not_mutate_input(suppliers):
    before = suppliers.copy(deep=True)
    run(suppliers, "supplier_disabled", alternative_supplier_id="SYN-002")
    assert_frame_equal(suppliers, before)
