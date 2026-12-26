# SupplyShield

**What happens to your supply if one supplier goes down?** SupplyShield is a Streamlit prototype that scores supplier risk, measures supplier concentration, summarises historical climate exposure and simulates supplier disruptions.

I built it as an independent student project to practise turning a business question into tested, explainable analytics.

> **All supplier data is synthetic.** Weather data comes from the public Open-Meteo archive. This is not a company product, and the results say nothing about any real supplier.

![Scenario simulator comparing delivered units and shortfall when a supplier becomes unavailable](docs/images/scenario.png)

## Example

The demo data has two flour suppliers: E covers 40% of demand, F covers 15%, and the remaining 45% is not recorded. If supplier E becomes unavailable, the simulator gives:

| | Baseline | E down, no alternative | E down, F takes over |
|---|---:|---:|---:|
| Units delivered (of 100 demanded) | 55 | 15 | 55 |
| Shortfall at recorded suppliers | 0 | 40 | 0 |
| Observed concentration (HHI) | 1,825 | 225 | 3,025 |

Moving the volume to F restores delivery, but leaves every recorded unit with one supplier. The HHI drop in the middle column is not an improvement: it falls only because less is delivered.

## Features

- **Supplier risk:** a transparent 0–100 score. Its climate input can come from real weather history.
- **Concentration:** HHI, CR1 and CR3 for recorded suppliers. Full-portfolio HHI is withheld when the data does not cover 100% of supply.
- **Climate intelligence:** historical temperature, rainfall, evapotranspiration and soil moisture, with completeness checks and an illustrative exposure score.
- **Scenario simulator:** capacity loss, supplier outage and supplier switch, limited by the alternative supplier's spare capacity.
- **Weight sensitivity:** shows which scores, ranks and risk levels change when the weights move.
- **CSV export:** every download records the settings used and is labelled as synthetic.

## Quick start

Requires Python 3.12.

```bash
git clone https://github.com/ozcanfatih551/SupplyShield.git
cd SupplyShield
```

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Then:

```bash
python -m pip install -r requirements-dev.txt
python -m streamlit run app.py
```

No API key is needed. Only the climate page uses the internet.

Run the checks with `pytest` (116 tests) and `ruff check .`.

## How the risk score works

```text
Risk = 0.35 × climate + 0.25 × concentration + 0.20 × lead time + 0.20 × substitution difficulty
```

Each input runs from 0 to 100, and higher means riskier. The weights are my own assumptions and have not been calibrated against real outcomes.

To use real weather, load a period on the Climate intelligence page, then open Supplier risk. The climate input switches from a synthetic value to a score based on how often days were hot (35 °C or more) or dry (1 mm of rain or less). The other three inputs stay synthetic.

With the demo data, moving any single weight by 10 percentage points changes no supplier's risk level. Only the two lowest-risk suppliers swap places. This tests the weights, not whether the score is right.

## Design decisions

- **Unknown stays unknown.** The unrecorded 45% of supply is never spread across known suppliers.
- **Bad input fails loudly.** Missing, non-numeric or out-of-range risk inputs raise an error instead of being filled in.
- **Missing weather is not zero.** Invalid observations are excluded, and a summary needs at least 80% valid days.
- **The public demo has a shared daily limit.** New weather requests stop before they reach Open-Meteo's free quota. Cached results and the other pages keep working.

## Limitations

- Six synthetic suppliers are enough to demonstrate the logic, not to validate it.
- The dry-day part of the climate score reaches its maximum once half the days are dry, so it cannot separate drier locations from each other. The app reports when this happens.
- Component scores are supplied in the dataset rather than derived from raw fields such as lead time in days.
- Historical weather is a proxy. It does not predict crop yield, supplier failure or financial loss.

## Project structure

```text
app.py                     Streamlit entry point
supplyshield/analytics/    Risk, concentration, climate and scenario logic
supplyshield/data_sources/ Open-Meteo client and demo data loader
supplyshield/pages/        User interface
tests/                     Automated tests
docs/                      Project charter and research notes
```

**Built with:** Python, Streamlit, pandas, NumPy, PyDeck, pytest, Ruff

## Author and licence

Fatih Özcan · [GitHub](https://github.com/ozcanfatih551)

Code: [MIT](LICENSE). Weather data: [Open-Meteo](https://open-meteo.com/).
