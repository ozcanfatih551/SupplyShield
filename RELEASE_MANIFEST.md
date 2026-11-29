# SupplyShield public source candidate manifest

Prepared 2026-11-29. Curated, separate, uncommitted export; no Git history. This package is not publication clearance.

## Included files

- `.gitignore`
- `app.py`
- `docs/DEPLOYMENT.md`
- `docs/product/PORTFOLIO_CASE_STUDY.md`
- `docs/PROJECT_CHARTER.md`
- `docs/RESEARCH_AND_DATA_FOUNDATION.md`
- `LICENSE`
- `README.md`
- `RELEASE_MANIFEST.md` (this manifest)
- `RELEASE_SHA256SUMS.txt` (SHA-256 hashes for all other included files)
- `requirements-dev.txt`
- `requirements.txt`
- `supplyshield/__init__.py`
- `supplyshield/analytics/__init__.py`
- `supplyshield/analytics/climate_exposure.py`
- `supplyshield/analytics/procurement_data_quality.py`
- `supplyshield/analytics/risk_engine.py`
- `supplyshield/analytics/scenario_simulator.py`
- `supplyshield/analytics/supplier_concentration.py`
- `supplyshield/data_sources/__init__.py`
- `supplyshield/data_sources/open_meteo.py`
- `supplyshield/data/suppliers_synthetic.csv`
- `supplyshield/pages/__init__.py`
- `supplyshield/pages/climate.py`
- `supplyshield/pages/dashboard.py`
- `supplyshield/pages/scenario.py`
- `supplyshield/pages/scenarios.py`
- `supplyshield/pages/suppliers.py`
- `supplyshield/services/__init__.py`
- `supplyshield/services/scenario_engine.py`
- `tests/test_climate_exposure.py`
- `tests/test_climate_page.py`
- `tests/test_open_meteo.py`
- `tests/test_procurement_data_quality.py`
- `tests/test_risk_engine.py`
- `tests/test_scenario_page.py`
- `tests/test_scenario_simulator.py`
- `tests/test_supplier_concentration.py`
- `tests/test_supplier_page.py`

## Excluded from this candidate

- `.git/` and all Git objects/history, including the two previously reported unreachable blobs.
- `.venv/`, caches, logs, environment/secrets files, local artifacts, IDE settings.
- `AGENTS.md`, `CLAUDE.md`, dated sprint/research/audit/process reports, and nonessential planning/interview/outreach artifacts. Original files are preserved.

## Review status

Selected files were independently copied from the source tree, hash-compared, and scanned with bounded credential patterns. This does not clear the original repository history or prove absence of binary/encoded/semantic privacy issues. Do not publish without owner approval and the release gates in `docs/DEPLOYMENT.md`.
