"""Deterministic, synthetic supplier capacity scenario calculations."""

from __future__ import annotations

from enum import Enum

import numpy as np
import pandas as pd

from supplyshield.analytics.procurement_data_quality import summarize_procurement_shares
from supplyshield.analytics.supplier_concentration import (
    calculate_full_portfolio_hhi,
    calculate_observed_supplier_concentration,
)

REQUIRED_COLUMNS = {
    "supplier_id",
    "supplier_name",
    "commodity",
    "procurement_share_pct",
    "capacity_index",
    "lead_time_days",
}


class ScenarioType(str, Enum):
    CAPACITY_LOSS = "capacity_loss"
    SUPPLIER_DISABLED = "supplier_disabled"
    SUPPLIER_SWITCH = "supplier_switch"


SCENARIO_LABELS = {
    ScenarioType.CAPACITY_LOSS.value: "Supplier capacity loss",
    ScenarioType.SUPPLIER_DISABLED.value: "Supplier unavailable",
    ScenarioType.SUPPLIER_SWITCH.value: "Switch supplier",
}


def _validate_inputs(
    suppliers: pd.DataFrame,
    commodity: str,
    scenario_type: ScenarioType | str,
    affected_supplier_id: str,
    demand_units: float,
    capacity_loss_pct: float,
    alternative_supplier_id: str | None,
) -> tuple[pd.DataFrame, ScenarioType, float, float]:
    missing = REQUIRED_COLUMNS.difference(suppliers.columns)
    if missing:
        raise ValueError(f"Missing scenario columns: {sorted(missing)}")
    try:
        demand = float(demand_units)
        capacity_loss = float(capacity_loss_pct)
    except (TypeError, ValueError) as exc:
        raise ValueError("demand_units and capacity_loss_pct must be numeric.") from exc
    if not np.isfinite(demand) or demand <= 0:
        raise ValueError("demand_units must be finite and greater than zero.")
    if not np.isfinite(capacity_loss) or not 0 <= capacity_loss <= 100:
        raise ValueError("capacity_loss_pct must be finite and between 0 and 100.")
    try:
        scenario = ScenarioType(scenario_type)
    except ValueError as exc:
        raise ValueError(
            f"scenario_type must be one of {[item.value for item in ScenarioType]}."
        ) from exc

    data = suppliers.loc[suppliers["commodity"].eq(commodity)].copy(deep=True)
    if data.empty:
        raise ValueError(f"No suppliers are available for commodity {commodity!r}.")
    # Reuse the approved share validation unchanged. The basis stays unknown.
    quality = summarize_procurement_shares(data, share_basis="unknown").iloc[0]
    shares_total = float(quality["recorded_share_total_pct"])
    if shares_total > 100:
        raise ValueError(
            "Scenario allocation cannot exceed demand when recorded shares exceed 100%."
        )

    try:
        for column in ("procurement_share_pct", "capacity_index", "lead_time_days"):
            data[column] = pd.to_numeric(data[column], errors="raise").astype(float)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "Scenario shares, capacity indices, and lead times must be numeric."
        ) from exc
    if not np.isfinite(
        data[["procurement_share_pct", "capacity_index", "lead_time_days"]].to_numpy()
    ).all():
        raise ValueError(
            "Scenario shares, capacity indices, and lead times must be finite."
        )
    if ((data["capacity_index"] < 0) | (data["capacity_index"] > 100)).any():
        raise ValueError(
            "capacity_index must be between 0 and 100 for this scenario assumption."
        )
    if (data["lead_time_days"] < 0).any():
        raise ValueError("lead_time_days cannot be negative.")

    if not data["supplier_id"].eq(affected_supplier_id).any():
        raise ValueError("The affected supplier must belong to the selected commodity.")
    if scenario == ScenarioType.SUPPLIER_SWITCH and not alternative_supplier_id:
        raise ValueError(
            "A compatible alternative supplier is required for a supplier switch."
        )
    if alternative_supplier_id:
        if alternative_supplier_id == affected_supplier_id:
            raise ValueError(
                "The alternative supplier must differ from the affected supplier."
            )
        if not data["supplier_id"].eq(alternative_supplier_id).any():
            raise ValueError(
                "The alternative supplier must supply the selected commodity."
            )
    return (
        data.sort_values("supplier_id", kind="mergesort").reset_index(drop=True),
        scenario,
        demand,
        capacity_loss,
    )


def _concentration_summary(
    supplier_results: pd.DataFrame,
    delivered_column: str,
    demand_units: float,
    full_hhi_status: str,
) -> dict:
    concentration_input = supplier_results[
        ["supplier_id", "commodity", delivered_column]
    ].rename(columns={delivered_column: "delivered_units"})
    concentration_input["procurement_share_pct"] = (
        concentration_input["delivered_units"] / demand_units * 100
    )
    observed = calculate_observed_supplier_concentration(concentration_input).iloc[0]
    return {
        "observed_hhi": float(observed["observed_hhi"]),
        "observed_cr1_pct": float(observed["observed_cr1_pct"]),
        "observed_cr3_pct": float(observed["observed_cr3_pct"]),
        "observed_supplier_count": int(observed["supplier_count"]),
        "observed_concentration_status": "observed_only",
        "full_portfolio_hhi": np.nan,
        "full_portfolio_hhi_status": full_hhi_status,
        "coverage_status": observed["coverage_status"],
        "concentration_warning": (
            "Observed metrics use delivered units as a share of synthetic scenario demand. "
            "They describe represented suppliers only; full portfolio HHI is unavailable."
        ),
    }


def _summarize_run(
    details: pd.DataFrame,
    allocated_column: str,
    capacity_column: str,
    delivered_column: str,
    demand_units: float,
    unmodeled_demand_units: float,
    concentration: dict,
) -> dict:
    allocated = float(details[allocated_column].sum())
    delivered = float(details[delivered_column].sum())
    capacity = float(details[capacity_column].sum())
    weighted_lead_time = (
        float((details[delivered_column] * details["lead_time_days"]).sum() / delivered)
        if delivered > 0
        else np.nan
    )
    return {
        "demand_units": demand_units,
        "available_capacity_units": capacity,
        "modeled_demand_units": allocated,
        "delivered_units": delivered,
        "unmet_demand_units": max(0.0, demand_units - delivered),
        "modeled_unmet_demand_units": max(0.0, allocated - delivered),
        "unmodeled_demand_units": unmodeled_demand_units,
        "demand_fulfillment_pct": delivered / demand_units * 100,
        "modeled_fill_rate_pct": delivered / allocated * 100
        if allocated > 0
        else np.nan,
        "weighted_avg_lead_time_days": weighted_lead_time,
        **concentration,
    }


def simulate_supplier_scenario(
    suppliers: pd.DataFrame,
    commodity: str,
    scenario_type: ScenarioType | str,
    affected_supplier_id: str,
    demand_units: float = 100.0,
    capacity_loss_pct: float = 0.0,
    alternative_supplier_id: str | None = None,
) -> dict:
    """Compare baseline and one scenario using isolated copies of synthetic data.

    Project assumptions: recorded procurement percentages represent the modeled
    demand allocation as-is (they are never normalized), and ``capacity_index``
    represents a percentage of synthetic scenario demand. Unrepresented demand
    remains unknown and is never allocated to supplier records.
    """
    data, scenario, demand, loss_pct = _validate_inputs(
        suppliers,
        commodity,
        scenario_type,
        affected_supplier_id,
        demand_units,
        capacity_loss_pct,
        alternative_supplier_id,
    )
    scope = summarize_procurement_shares(data, share_basis="unknown").iloc[0]
    full_hhi = calculate_full_portfolio_hhi(data, share_basis="unknown").iloc[0]
    full_hhi_status = str(full_hhi["full_portfolio_hhi_status"])

    details = data[
        [
            "supplier_id",
            "supplier_name",
            "commodity",
            "procurement_share_pct",
            "capacity_index",
            "lead_time_days",
        ]
    ].copy(deep=True)
    details["baseline_allocated_units"] = (
        demand * details["procurement_share_pct"] / 100
    )
    details["baseline_capacity_units"] = demand * details["capacity_index"] / 100
    details["baseline_delivered_units"] = np.minimum(
        details["baseline_allocated_units"], details["baseline_capacity_units"]
    )
    details["scenario_allocated_units"] = details["baseline_allocated_units"].copy()
    details["scenario_capacity_units"] = details["baseline_capacity_units"].copy()
    source_index = details.index[details["supplier_id"].eq(affected_supplier_id)][0]
    alternative_index = (
        details.index[details["supplier_id"].eq(alternative_supplier_id)][0]
        if alternative_supplier_id
        else None
    )
    transferred_units = 0.0
    requested_transfer_units = 0.0

    if scenario == ScenarioType.CAPACITY_LOSS:
        details.loc[source_index, "scenario_capacity_units"] *= 1 - loss_pct / 100
    elif scenario == ScenarioType.SUPPLIER_DISABLED:
        details.loc[source_index, "scenario_capacity_units"] = 0.0
    elif scenario == ScenarioType.SUPPLIER_SWITCH:
        requested_transfer_units = float(
            details.loc[source_index, "scenario_allocated_units"]
        )
        details.loc[source_index, "scenario_allocated_units"] = 0.0
        alternative_headroom = max(
            0.0,
            float(details.loc[alternative_index, "scenario_capacity_units"])
            - float(details.loc[alternative_index, "scenario_allocated_units"]),
        )
        transferred_units = min(requested_transfer_units, alternative_headroom)
        details.loc[alternative_index, "scenario_allocated_units"] += (
            requested_transfer_units
        )

    if alternative_index is not None and scenario in {
        ScenarioType.CAPACITY_LOSS,
        ScenarioType.SUPPLIER_DISABLED,
    }:
        source_gap = max(
            0.0,
            float(details.loc[source_index, "scenario_allocated_units"])
            - float(details.loc[source_index, "scenario_capacity_units"]),
        )
        alternative_headroom = max(
            0.0,
            float(details.loc[alternative_index, "scenario_capacity_units"])
            - float(details.loc[alternative_index, "scenario_allocated_units"]),
        )
        transferred_units = min(source_gap, alternative_headroom)
        requested_transfer_units = source_gap
        details.loc[source_index, "scenario_allocated_units"] -= transferred_units
        details.loc[alternative_index, "scenario_allocated_units"] += transferred_units

    details["scenario_delivered_units"] = np.minimum(
        details["scenario_allocated_units"], details["scenario_capacity_units"]
    )
    details["scenario_unmet_modeled_units"] = (
        details["scenario_allocated_units"] - details["scenario_delivered_units"]
    ).clip(lower=0)
    details["baseline_unmet_modeled_units"] = (
        details["baseline_allocated_units"] - details["baseline_delivered_units"]
    ).clip(lower=0)

    baseline_concentration = _concentration_summary(
        details, "baseline_delivered_units", demand, full_hhi_status
    )
    scenario_concentration = _concentration_summary(
        details, "scenario_delivered_units", demand, full_hhi_status
    )
    unmodeled = max(
        0.0, demand - float(scope["recorded_share_total_pct"]) * demand / 100
    )
    baseline = _summarize_run(
        details,
        "baseline_allocated_units",
        "baseline_capacity_units",
        "baseline_delivered_units",
        demand,
        unmodeled,
        baseline_concentration,
    )
    scenario_summary = _summarize_run(
        details,
        "scenario_allocated_units",
        "scenario_capacity_units",
        "scenario_delivered_units",
        demand,
        unmodeled,
        scenario_concentration,
    )
    metric_units = {
        "demand_units": "synthetic units",
        "available_capacity_units": "synthetic units",
        "modeled_demand_units": "synthetic units",
        "delivered_units": "synthetic units",
        "unmet_demand_units": "synthetic units",
        "modeled_unmet_demand_units": "synthetic units",
        "unmodeled_demand_units": "synthetic units",
        "demand_fulfillment_pct": "%",
        "modeled_fill_rate_pct": "%",
        "weighted_avg_lead_time_days": "days",
        "observed_hhi": "HHI points (observed only)",
        "observed_cr1_pct": "% of scenario demand",
        "observed_cr3_pct": "% of scenario demand",
    }
    comparison = pd.DataFrame(
        [
            {
                "metric": metric,
                "baseline": baseline[metric],
                "scenario": scenario_summary[metric],
                "difference": (
                    scenario_summary[metric] - baseline[metric]
                    if pd.notna(scenario_summary[metric]) and pd.notna(baseline[metric])
                    else np.nan
                ),
                "unit": unit,
            }
            for metric, unit in metric_units.items()
        ]
    )
    warnings = [
        "Capacity index is interpreted as a percent of the synthetic scenario demand; this scale is a project assumption.",
        "Recorded procurement shares are used as-is. The unexplained share is unmodeled, not assigned to any supplier.",
        "Observed HHI/CR values cover represented supplier deliveries only. Full portfolio HHI is unavailable because scope and share basis are unresolved.",
        "All quantities and outputs are synthetic scenario units, not actual company demand, capacity, disruption, or financial loss.",
    ]
    return {
        "scenario_type": scenario.value,
        "scenario_label": SCENARIO_LABELS[scenario.value],
        "commodity": commodity,
        "affected_supplier_id": affected_supplier_id,
        "alternative_supplier_id": alternative_supplier_id,
        "capacity_loss_pct": loss_pct
        if scenario == ScenarioType.CAPACITY_LOSS
        else 0.0,
        "requested_transfer_units": requested_transfer_units,
        "transferred_units": transferred_units,
        "recorded_share_total_pct": float(scope["recorded_share_total_pct"]),
        "coverage_status": str(scope["coverage_status"]),
        "full_portfolio_hhi_status": full_hhi_status,
        "baseline": baseline,
        "scenario": scenario_summary,
        "difference": {
            metric: (
                scenario_summary[metric] - baseline[metric]
                if pd.notna(scenario_summary[metric]) and pd.notna(baseline[metric])
                else np.nan
            )
            for metric in metric_units
        },
        "comparison": comparison,
        "supplier_details": details,
        "warnings": warnings,
    }
