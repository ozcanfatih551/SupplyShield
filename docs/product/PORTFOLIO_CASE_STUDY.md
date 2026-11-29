# SupplyShield: Climate-Aware Supply Chain Risk Intelligence

**Independent product-management portfolio case study · Prototype · 2026**

## Problem and opportunity

Supply-chain teams may need to consider supplier dependency, lead times and environmental exposure together. This is a problem hypothesis, not a validated customer finding. TAB Gida informed public research context only; it did not commission, endorse, deploy or validate this project.

## Product and research approach

The approach was to build an explainable, small-scope Streamlit prototype and make data limitations visible. Supplier identities and procurement attributes are synthetic. Open-Meteo historical reanalysis is used as an environmental proxy at synthetic coordinates. No user interviews or measured business outcomes are claimed; a research plan is included for future validation.

## MVP scope and architecture

Four navigable modules: overview, climate intelligence, supplier risk and scenario simulator. Analytics live under `supplyshield/analytics`, source integration under `data_sources`, and presentation under `pages`. Pytest covers analytics, data source and Streamlit page behavior. The supplier risk formula is a documented weighted score; climate exposure remains separate. Concentration includes observed HHI/CR1/CR3 and gates full-portfolio HHI. Scenarios calculate deterministic baseline and capacity/sourcing alternatives without mutating source records.

## Product decisions and implementation

Key decisions: leave the unexplained 45% procurement share undistributed; do not imply full portfolio coverage; label observed-only concentration; preserve missing weather observations; keep climate exposure out of the overall risk formula; treat capacity-index interpretation as a provisional explicit assumption. This favors traceability over false precision.

## Data limitations and QA

All supplier data are synthetic and procurement share basis is unknown. Climate data are reanalysis proxies, not supplier-site measurements or crop/loss outcomes. Scenario capacity, compatibility and demand are assumptions. Full pytest currently has an AppTest timeout on the full mocked climate-analysis interaction; see QA report/status before demo. Ruff and compile checks pass; scenario-page tests exercise rendering and interaction. No performance or customer impact claim is made.

## Learning and next steps

The prototype demonstrates that coverage rules and uncertainty labels are product requirements, not implementation details. Next: profile and optimize the climate interaction without weakening tests; validate terminology and workflow with consented interviews; define procurement-share denominator and capacity semantics using authorized data dictionaries; then retest usability and reliability. Future AI capabilities are exploratory only and require representative data, evaluation and human oversight.
