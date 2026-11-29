import streamlit as st

from supplyshield.pages import dashboard

st.set_page_config(page_title="SupplyShield", page_icon="🌦️", layout="wide")
pages = [
    st.Page(dashboard.render, title="Overview", url_path="overview", default=True),
    st.Page("supplyshield/pages/climate.py", title="Climate intelligence", url_path="climate-intelligence"),
    st.Page("supplyshield/pages/suppliers.py", title="Supplier risk", url_path="supplier-risk"),
    st.Page("supplyshield/pages/scenario.py", title="Scenario simulator", url_path="scenario-simulator"),
]
st.navigation(pages).run()
