import streamlit as st

from supplyshield.analytics.risk_engine import calculate_supplier_risk
from supplyshield.analytics.supplier_concentration import (
    calculate_full_portfolio_hhi,
    calculate_observed_supplier_concentration,
)
from supplyshield.data_sources.open_meteo import load_synthetic_suppliers


def render():
    st.title("Supplier risk")
    st.caption("All supplier and procurement attributes shown here are synthetic.")
    suppliers = load_synthetic_suppliers()
    st.warning(
        "Synthetic demonstration data only; this is not TAB Gida supplier risk. "
        "Each commodity has 55% recorded procurement share; the remaining 45% is unknown and is not allocated.",
        title="Scope limitation",
    )
    scored = calculate_supplier_risk(suppliers)
    st.dataframe(scored, width="stretch", hide_index=True)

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
