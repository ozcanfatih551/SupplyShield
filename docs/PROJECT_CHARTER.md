# SupplyShield – Project Charter
**Version:** 1.0 | **Start:** 19 November 2026 | **Duration:** 4 weeks  
**Research context:** TAB Gıda public disclosures | **Product:** BI and decision-support prototype

## Vision
Build a small, transparent prototype that explores how climate exposure and supplier dependency can be considered together when reviewing supply-chain continuity risks.

## Problem hypothesis
When a sourcing region experiences elevated climate exposure, procurement teams may benefit from a consolidated view of affected commodities, supplier dependencies, lead-time constraints and illustrative alternatives. This is a hypothesis to validate, not a confirmed unmet need at TAB Gıda.

## Research question
When climate exposure increases in a sourcing region, which synthetic supplier/commodity combinations should be reviewed first, and how do alternative sourcing scenarios change modelled risk?

## Target users
Supply-chain managers, procurement specialists, operations managers and sustainability/risk teams.

## MVP scope
1. Portfolio dashboard.
2. Historical climate indicators by location.
3. Explainable supplier risk scores.
4. Alternative-sourcing scenario comparison.
5. Downloadable analysis and methodology notes.

### Out of scope
ERP integration, purchase-order execution, real supplier onboarding, production ML forecasting, automated procurement and claims of realised company savings.

## Data strategy
**Public:** Open-Meteo Historical Weather API; TÜİK public statistics where relevant.  
**Synthetic:** supplier identities, commodity relationships, procurement shares, capacities, lead times and substitutability attributes. Synthetic records must never be represented as company facts.

## Initial risk model
`Risk = 0.35 × Climate + 0.25 × Concentration + 0.20 × LeadTime + 0.20 × SubstitutionDifficulty`

All components are 0–100, where higher means higher risk. Weights are provisional assumptions, not TAB Gıda's internal methodology. Document rationale and perform sensitivity tests.

## Success criteria
- App launches from documented setup.
- Five MVP modules are navigable.
- Public data source, units and date range are visible.
- Synthetic data is labelled in UI and exports.
- Risk scores are traceable to components.
- Scenario comparisons are reproducible.
- Unit tests cover score bounds, missing values and weights.
- Demo makes no unsupported company-performance claims.

## Four-week plan
**Week 1:** company/context research, data dictionary, synthetic dataset and data ingestion.  
**Week 2:** climate indicators, risk normalisation, risk engine and tests.  
**Week 3:** Streamlit dashboard, supplier analysis, maps and scenario simulator.  
**Week 4:** scenario validation, sensitivity analysis, polish, README, demo and company-facing presentation.

## Key risks
- No internal data: use synthetic records and seek expert feedback.
- Climate proxy limitations: do not call indicators crop-yield or loss predictions.
- Arbitrary weights: document and sensitivity-test.
- Scope creep: defer ERP, ML and automated purchasing.
- Licensing: review source terms and include attribution.

## Communication rules
This is an independent portfolio prototype. Do not imply partnership, endorsement, deployment or access to confidential information. Clearly distinguish public facts, assumptions and simulated outputs.
