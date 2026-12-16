import streamlit as st

from supplyshield.analytics.climate_link import apply_climate_exposure
from supplyshield.analytics.risk_engine import DEFAULT_WEIGHTS, calculate_supplier_risk
from supplyshield.analytics.supplier_concentration import (
    calculate_full_portfolio_hhi,
    calculate_observed_supplier_concentration,
)
from supplyshield.analytics.weight_sensitivity import calculate_weight_sensitivity
from supplyshield.data_sources.open_meteo import load_synthetic_suppliers
from supplyshield.pages.export import to_labelled_csv

SYNTHETIC_INPUT = "Synthetic demo value"
WEATHER_INPUT = "Open-Meteo weather history"


def _select_climate_input(suppliers):
    """Return risk inputs and a description of the climate source in use."""
    link = st.session_state.get("climate_link")
    if link is None:
        st.info(
            "The climate input is currently a synthetic demo value. Load a period on the "
            "Climate intelligence page to score suppliers with real weather history instead."
        )
        return suppliers, SYNTHETIC_INPUT

    choice = st.radio(
        "Climate input", [WEATHER_INPUT, SYNTHETIC_INPUT], horizontal=True, key="risk_climate_input"
    )
    if choice == SYNTHETIC_INPUT:
        return suppliers, SYNTHETIC_INPUT

    linked, unavailable = apply_climate_exposure(suppliers, link["scores"])
    st.caption(
        f"Climate input calculated from Open-Meteo data for {link['start']} to {link['end']}. "
        "All other inputs remain synthetic."
    )
    if link["days"] < 365:
        st.warning(
            "This period is shorter than a year, so the score mostly reflects the season selected.",
            title="Seasonal bias",
        )
    if unavailable:
        st.warning(
            f"Not scored, because weather data was missing or incomplete: {', '.join(unavailable)}.",
            title="Incomplete weather data",
        )
    return linked, f"{WEATHER_INPUT} {link['start']} to {link['end']}"


def render():
    st.title("Supplier risk")
    st.caption("All supplier and procurement attributes shown here are synthetic.")
    suppliers = load_synthetic_suppliers()
    st.warning(
        "Synthetic demonstration data only; no real supplier is represented. "
        "Each commodity has 55% recorded procurement share; the remaining 45% is unknown and is not allocated.",
        title="Scope limitation",
    )

    risk_inputs, climate_source = _select_climate_input(suppliers)
    if risk_inputs.empty:
        st.error("No supplier can be scored with this weather period.")
    else:
        scored = calculate_supplier_risk(risk_inputs)
        if "synthetic_climate_score" in scored:
            synthetic = calculate_supplier_risk(suppliers).set_index("supplier_id")["risk_score"]
            scored["risk_score_with_synthetic_climate"] = scored["supplier_id"].map(synthetic)
        first = [
            "supplier_name", "commodity", "region", "risk_score", "risk_level",
            *[name for name in ("risk_score_with_synthetic_climate",) if name in scored],
            *DEFAULT_WEIGHTS,
        ]
        scored = scored[first + [name for name in scored.columns if name not in first]]
        st.dataframe(scored, width="stretch", hide_index=True)
        st.download_button(
            "Download risk scores (CSV)",
            to_labelled_csv(
                scored,
                climate_input=climate_source,
                **{f"weight_{name}": weight for name, weight in DEFAULT_WEIGHTS.items()},
            ),
            file_name="supplyshield_risk_scores.csv",
            mime="text/csv",
            key="download_risk",
        )

        st.subheader("Weight sensitivity")
        shift_points = st.slider(
            "Change each weight by (percentage points)", 5, 20, 10, step=5, key="sensitivity_shift"
        )
        sensitivity = calculate_weight_sensitivity(risk_inputs, shift_points / 100)
        changed = int((~sensitivity["level_is_stable"]).sum())
        st.write(
            f"{changed} of {len(sensitivity)} suppliers change risk level when one weight moves "
            f"by {shift_points} points."
        )
        st.dataframe(sensitivity, hide_index=True)
        st.caption(
            "Each weight is raised and lowered in turn while the others are rescaled to keep the total at 100%. "
            "Rank 1 is the highest risk. This tests the assumed weights, not the accuracy of the score."
        )

    st.subheader("Observed supplier concentration")
    observed = calculate_observed_supplier_concentration(suppliers)
    full = calculate_full_portfolio_hhi(suppliers, share_basis="unknown")
    concentration = observed.merge(
        full[["commodity", "full_portfolio_hhi", "full_portfolio_hhi_status"]],
        on="commodity", validate="one_to_one",
    )
    st.dataframe(concentration, hide_index=True)
    st.caption(
        "Observed HHI/CR1/CR3 summarize recorded shares only. Full portfolio HHI is unavailable "
        "because share basis and complete coverage are unverified."
    )


if __name__ == "__main__":
    render()
