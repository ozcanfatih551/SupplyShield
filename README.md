# SupplyShield
Climate-Aware Supply Chain Risk Intelligence — independent four-week MVP.

> Research prototype only. This project uses public climate data and synthetic procurement records. It is not TAB Gıda software, internal data, or an endorsed/deployed company solution.

## Stack
Python 3.12 · Streamlit · Pandas · NumPy · PyDeck · Requests

## Windows PowerShell setup
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m streamlit run app.py --server.address=127.0.0.1
```
If activation is blocked:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Runtime hosting installs use `requirements.txt`; `requirements-dev.txt` adds only test and lint tools.

## Tests
```powershell
pytest
ruff check .
```

## Data integrity
- Supplier names, commodities, procurement shares, capacities, lead times and risk inputs are synthetic.
- Historical reanalysis weather is a climate-exposure proxy, not a direct measurement of crop yield, supplier performance or financial loss.
- Record source, units, coordinates and retrieval date for public data.
- Do not claim company savings, prevented losses, model accuracy or company endorsement without evidence.
- The documented run command is local-only; public deployment is not approved. The Climate Intelligence page calls the public Open-Meteo historical archive with a 30-second timeout. A submission may request all six synthetic locations; the selected period plus its equal-length reference period is capped at 1,460 combined days, and cached responses are retained for six hours with a 12-entry limit. These controls reduce repeated and oversized requests but are not an application-level rate limit or access control.

See `docs/PROJECT_CHARTER.md` and `docs/RESEARCH_AND_DATA_FOUNDATION.md`.

Deployment preparation: see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). A private preview is the only prepared hosting mode; public hosting is not approved.
