"""Streamlit scenario simulator for the synthetic supplier portfolio."""

import pandas as pd
import streamlit as st

from supplyshield.analytics.procurement_data_quality import summarize_procurement_shares
from supplyshield.analytics.scenario_simulator import (
    SCENARIO_LABELS,
    ScenarioType,
    simulate_supplier_scenario,
)
from supplyshield.data_sources.open_meteo import load_synthetic_suppliers
from supplyshield.pages.export import to_labelled_csv


def _supplier_label(suppliers: pd.DataFrame, supplier_id: str) -> str:
    row = suppliers.loc[suppliers["supplier_id"].eq(supplier_id)].iloc[0]
    return f"{row['supplier_name']} | {row['region']}"


def _format_value(value, unit: str) -> str:
    if pd.isna(value):
        return "Unavailable"
    if unit == "%":
        return f"{value:.1f}%"
    if unit == "days":
        return f"{value:.2f} days"
    if unit.startswith("HHI"):
        return f"{value:.0f}"
    return f"{value:.1f}"


def render() -> None:
    st.title("Scenario simulator")
    st.caption(
        "Capacity and sourcing what-if analysis using synthetic supplier records"
    )
    st.warning(
        "Supplier names, procurement shares, capacity indices, lead times and locations are synthetic. "
        "This simulator does not estimate any real company's operations, losses or savings.",
        title="Research prototype",
    )

    suppliers = load_synthetic_suppliers()
    scenario_type = st.selectbox(
        "Scenario type",
        [item.value for item in ScenarioType],
        format_func=lambda value: SCENARIO_LABELS[value],
        key="scenario_type",
    )
    commodity_options = sorted(suppliers["commodity"].dropna().unique().tolist())
    commodity = st.selectbox("Commodity", commodity_options, key="scenario_commodity")
    commodity_suppliers = suppliers.loc[suppliers["commodity"].eq(commodity)].copy()
    supplier_ids = commodity_suppliers["supplier_id"].tolist()
    affected_supplier_id = st.selectbox(
        "Affected supplier",
        supplier_ids,
        format_func=lambda supplier_id: _supplier_label(
            commodity_suppliers, supplier_id
        ),
        key="scenario_affected_supplier",
    )
    capacity_loss_pct = 0.0
    if scenario_type == ScenarioType.CAPACITY_LOSS.value:
        capacity_loss_pct = st.slider(
            "Capacity reduction",
            min_value=0,
            max_value=100,
            value=60,
            step=5,
            format="%d%%",
            key="scenario_capacity_loss_pct",
        )

    alternative_ids = [
        supplier_id
        for supplier_id in supplier_ids
        if supplier_id != affected_supplier_id
    ]
    if scenario_type == ScenarioType.SUPPLIER_SWITCH.value:
        if alternative_ids:
            alternative_supplier_id = st.selectbox(
                "Alternative supplier",
                alternative_ids,
                format_func=lambda supplier_id: _supplier_label(
                    commodity_suppliers, supplier_id
                ),
                key="scenario_alternative_supplier",
            )
        else:
            alternative_supplier_id = None
            st.error("This commodity has no other recorded supplier to switch to.")
    else:
        alternative_supplier_id = st.selectbox(
            "Alternative supplier (optional)",
            [None, *alternative_ids],
            format_func=lambda supplier_id: (
                "No alternative selected"
                if supplier_id is None
                else _supplier_label(commodity_suppliers, supplier_id)
            ),
            key="scenario_alternative_supplier_optional",
        )

    demand_units = st.number_input(
        "Scenario demand (synthetic units)",
        min_value=1.0,
        max_value=100_000.0,
        value=100.0,
        step=10.0,
        key="scenario_demand_units",
    )
    scope = summarize_procurement_shares(
        commodity_suppliers, share_basis="unknown"
    ).iloc[0]
    st.caption(
        f"Recorded shares for {commodity}: {scope['recorded_share_total_pct']:.1f}%. "
        "The remaining scope is unknown and is not redistributed."
    )
    st.caption(
        "Capacity assumption: each capacity_index is treated as a percentage of this scenario's synthetic demand. "
        "Recorded procurement shares set the modeled baseline allocation as-is."
    )

    can_run = (
        scenario_type != ScenarioType.SUPPLIER_SWITCH.value
        or alternative_supplier_id is not None
    )
    if st.button("Run simulation", type="primary", disabled=not can_run):
        try:
            result = simulate_supplier_scenario(
                suppliers=suppliers,
                commodity=commodity,
                scenario_type=scenario_type,
                affected_supplier_id=affected_supplier_id,
                demand_units=demand_units,
                capacity_loss_pct=capacity_loss_pct,
                alternative_supplier_id=alternative_supplier_id,
            )
            st.session_state["scenario_simulation"] = {
                "parameters": {
                    "scenario_type": scenario_type,
                    "commodity": commodity,
                    "affected_supplier_id": affected_supplier_id,
                    "capacity_loss_pct": capacity_loss_pct,
                    "alternative_supplier_id": alternative_supplier_id,
                    "demand_units": float(demand_units),
                },
                "result": result,
            }
        except ValueError as exc:
            st.error(str(exc), title="Simulation could not run")
            return

    saved = st.session_state.get("scenario_simulation")
    current_parameters = {
        "scenario_type": scenario_type,
        "commodity": commodity,
        "affected_supplier_id": affected_supplier_id,
        "capacity_loss_pct": capacity_loss_pct,
        "alternative_supplier_id": alternative_supplier_id,
        "demand_units": float(demand_units),
    }
    if saved is None:
        st.info("Choose scenario settings and run the simulation to see results.")
        return
    if saved["parameters"] != current_parameters:
        st.info(
            "Scenario inputs changed. Run the simulation again to refresh the displayed results."
        )
        return

    result = saved["result"]
    baseline, scenario = result["baseline"], result["scenario"]
    st.subheader("Baseline and scenario comparison")
    delivered_delta = result["difference"]["delivered_units"]
    unmet_delta = result["difference"]["modeled_unmet_demand_units"]
    with st.container(horizontal=True):
        st.metric(
            "Baseline delivered",
            _format_value(baseline["delivered_units"], "synthetic units"),
            border=True,
        )
        st.metric(
            "Scenario delivered",
            _format_value(scenario["delivered_units"], "synthetic units"),
            f"{delivered_delta:+.1f}",
            border=True,
        )
        st.metric(
            "Baseline shortfall",
            _format_value(baseline["modeled_unmet_demand_units"], "synthetic units"),
            border=True,
        )
        st.metric(
            "Scenario shortfall",
            _format_value(scenario["modeled_unmet_demand_units"], "synthetic units"),
            f"{unmet_delta:+.1f}",
            delta_color="inverse",
            border=True,
        )
        st.metric(
            "Scenario weighted lead time",
            _format_value(scenario["weighted_avg_lead_time_days"], "days"),
            (
                f"{result['difference']['weighted_avg_lead_time_days']:+.2f} days"
                if pd.notna(result["difference"]["weighted_avg_lead_time_days"])
                else None
            ),
            delta_color="inverse",
            border=True,
        )
    st.caption(
        f"Shortfall covers recorded suppliers only. A further {scenario['unmodeled_demand_units']:.1f} units of demand "
        "have no recorded supplier, so whether they are delivered is unknown."
    )
    st.dataframe(
        result["comparison"],
        hide_index=True,
        alt="Baseline, scenario and difference for demand, capacity, lead time and observed concentration",
    )

    chart = pd.DataFrame(
        {
            "Baseline": [baseline["delivered_units"], baseline["modeled_unmet_demand_units"]],
            "Scenario": [scenario["delivered_units"], scenario["modeled_unmet_demand_units"]],
        },
        index=["Delivered", "Shortfall"],
    )
    st.bar_chart(
        chart,
        y_label="Synthetic demand units",
        stack=False,
        alt="Baseline versus scenario delivered units and shortfall",
    )

    run_settings = {
        "scenario": result["scenario_label"],
        "commodity": result["commodity"],
        "affected_supplier_id": result["affected_supplier_id"],
        "alternative_supplier_id": result["alternative_supplier_id"] or "none",
        "capacity_loss_pct": result["capacity_loss_pct"],
    }
    st.download_button(
        "Download comparison (CSV)",
        to_labelled_csv(
            result["comparison"].rename(columns={"scenario": "scenario_value"}), **run_settings
        ),
        file_name="supplyshield_scenario_comparison.csv",
        mime="text/csv",
        key="download_scenario",
    )

    st.subheader("Observed supplier concentration")
    st.caption(
        "Observed HHI, CR1 and CR3 are calculated from represented delivered units as a percentage of scenario demand. "
        "The figures are not normalized to the observed suppliers and are not full-portfolio concentration."
    )
    concentration = result["comparison"].loc[
        result["comparison"]["metric"].isin(
            ["observed_hhi", "observed_cr1_pct", "observed_cr3_pct"]
        )
    ]
    st.dataframe(
        concentration,
        hide_index=True,
        alt="Observed HHI, CR1 and CR3 comparison for recorded suppliers",
    )
    st.warning(
        "Full portfolio HHI is unavailable because procurement scope and share basis are unresolved. "
        "The current synthetic file records 55% for each commodity; the unrecorded scope is not assigned.",
        title="Concentration coverage limitation",
    )

    st.subheader("Supplier-level scenario allocation")
    detail_columns = [
        "supplier_name",
        "procurement_share_pct",
        "baseline_capacity_units",
        "baseline_allocated_units",
        "baseline_delivered_units",
        "scenario_capacity_units",
        "scenario_allocated_units",
        "scenario_delivered_units",
        "scenario_unmet_modeled_units",
        "lead_time_days",
    ]
    st.dataframe(
        result["supplier_details"][detail_columns],
        hide_index=True,
        alt="Supplier-level baseline and scenario allocation, capacity and delivery",
    )
    if result["alternative_supplier_id"]:
        st.metric(
            "Capacity transferred to alternative",
            _format_value(result["transferred_units"], "synthetic units"),
            f"{result['requested_transfer_units']:.1f} requested",
        )

    with st.expander("Assumptions and limitations"):
        for warning in result["warnings"]:
            st.write(f"- {warning}")
        st.write(
            "Weighted average lead time is calculated as Σ(delivered units × supplier lead time) / total delivered units. "
            "Suppliers are only considered compatible when they share the selected commodity. Alternative transfers are "
            "limited by the alternative supplier's remaining scenario capacity."
        )


if __name__ == "__main__":
    render()
