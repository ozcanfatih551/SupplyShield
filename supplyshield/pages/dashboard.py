import streamlit as st

from supplyshield.analytics.risk_engine import calculate_supplier_risk
from supplyshield.data_sources.open_meteo import load_synthetic_suppliers


def render():
    st.title("SupplyShield")
    st.caption("Independent research prototype · Synthetic procurement data")
    st.warning(
        "Demonstration only. Supplier and procurement attributes are synthetic; no real company is represented. "
        "Each commodity has 55% recorded share; the remaining 45% is unknown and is not allocated.",
        title="Synthetic data and coverage",
    )
    scored = calculate_supplier_risk(load_synthetic_suppliers())
    a, b, c = st.columns(3)
    a.metric("Demo suppliers", len(scored))
    b.metric("Demo commodities", scored["commodity"].nunique())
    c.metric("Average modelled risk", f'{scored["risk_score"].mean():.1f}/100')
    st.dataframe(scored[["supplier_name", "commodity", "region", "risk_score", "risk_level"]], width="stretch", hide_index=True)
    st.caption(
        "This overview uses the synthetic climate input. The Supplier risk page can use real weather history instead."
    )
