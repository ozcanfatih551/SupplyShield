"""Open-Meteo historical reanalysis access and synthetic supplier loading."""

from datetime import UTC, date, datetime
from math import isfinite
from pathlib import Path
from typing import Any

import pandas as pd
import requests

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "suppliers_synthetic.csv"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
REQUESTED_DATASET = "Open-Meteo Historical Weather API (default model selection)"
DAILY_VARIABLES = (
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "et0_fao_evapotranspiration",
    "soil_moisture_0_to_100cm_mean",
)
REQUEST_TIMEOUT_SECONDS = 30
# Bound the combined selected and reference window used by the climate page.
# This caps each per-location API response at four years of daily data.
MAX_REQUEST_DAYS = 1460


class WeatherDataError(RuntimeError):
    """Raised when a weather request fails or its response is unusable."""


def load_synthetic_suppliers() -> pd.DataFrame:
    """Load illustrative supplier records; these are not company data."""
    return pd.read_csv(DATA_FILE)


def _validate_request(
    latitude: float, longitude: float, start_date: str, end_date: str
) -> tuple[float, float, date, date]:
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError) as exc:
        raise ValueError("Latitude and longitude must be numeric.") from exc
    if not isfinite(lat) or not -90 <= lat <= 90:
        raise ValueError("Latitude must be finite and between -90 and 90.")
    if not isfinite(lon) or not -180 <= lon <= 180:
        raise ValueError("Longitude must be finite and between -180 and 180.")
    try:
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
    except (TypeError, ValueError) as exc:
        raise ValueError("Dates must use ISO format YYYY-MM-DD.") from exc
    if start > end:
        raise ValueError("start_date must be on or before end_date.")
    if (end - start).days + 1 > MAX_REQUEST_DAYS:
        raise ValueError(f"Date range must not exceed {MAX_REQUEST_DAYS} days.")
    return lat, lon, start, end


def _numeric_value(value: Any) -> tuple[float, str]:
    if value is None or pd.isna(value):
        return float("nan"), "missing"
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return float("nan"), "invalid"
    if not isfinite(parsed):
        return float("nan"), "invalid"
    return parsed, "ok"


def _within_physical_range(variable: str, value: float) -> bool:
    if variable in {"temperature_2m_mean", "temperature_2m_max", "temperature_2m_min"}:
        return -100 <= value <= 70
    if variable in {"precipitation_sum", "et0_fao_evapotranspiration"}:
        return value >= 0
    if variable == "soil_moisture_0_to_100cm_mean":
        return 0 <= value <= 1
    return True


def fetch_historical_weather(
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
) -> pd.DataFrame:
    """Fetch daily reanalysis observations in a traceable long-form DataFrame.

    Missing or non-numeric observations are retained with a NaN value and a
    ``quality_status`` of ``missing`` or ``invalid``. All climate values are
    exposure proxies, not crop-yield, supplier-performance, or loss measures.
    """
    lat, lon, start, end = _validate_request(
        latitude, longitude, start_date, end_date
    )
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "daily": ",".join(DAILY_VARIABLES),
        "timezone": "auto",
    }
    try:
        response = requests.get(
            ARCHIVE_URL, params=params, timeout=REQUEST_TIMEOUT_SECONDS
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        # Keep provider/network details out of user-visible Streamlit errors.
        raise WeatherDataError(
            "Open-Meteo request failed. Try again later."
        ) from exc

    try:
        payload = response.json()
    except (ValueError, requests.exceptions.JSONDecodeError) as exc:
        raise WeatherDataError("Open-Meteo returned invalid JSON.") from exc
    if not isinstance(payload, dict) or payload.get("error"):
        raise WeatherDataError("Open-Meteo reported an API error.")

    daily = payload.get("daily")
    units = payload.get("daily_units")
    if not isinstance(daily, dict) or not isinstance(units, dict):
        raise WeatherDataError("Open-Meteo response is missing daily data or units.")
    dates = daily.get("time")
    if not isinstance(dates, list) or not dates:
        raise WeatherDataError("Open-Meteo response contains no daily observations.")
    for variable in DAILY_VARIABLES:
        if variable not in daily or variable not in units:
            raise WeatherDataError(f"Open-Meteo response is missing {variable} or its unit.")
        if not isinstance(daily[variable], list) or len(daily[variable]) != len(dates):
            raise WeatherDataError(f"Open-Meteo returned misaligned values for {variable}.")

    try:
        observed_dates = [date.fromisoformat(item) for item in dates]
    except (TypeError, ValueError) as exc:
        raise WeatherDataError("Open-Meteo returned an invalid observation date.") from exc
    if any(observed < start or observed > end for observed in observed_dates):
        raise WeatherDataError("Open-Meteo returned dates outside the requested range.")
    if len(set(observed_dates)) != len(observed_dates):
        raise WeatherDataError("Open-Meteo returned duplicate observation dates.")

    retrieved_at = datetime.now(UTC).isoformat()
    grid_lat = payload.get("latitude")
    grid_lon = payload.get("longitude")
    base_metadata = {
        "source": "Open-Meteo Historical Weather API",
        "dataset": REQUESTED_DATASET,
        "requested_latitude": lat,
        "requested_longitude": lon,
        "grid_latitude": grid_lat,
        "grid_longitude": grid_lon,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "timezone": payload.get("timezone"),
        "timezone_abbreviation": payload.get("timezone_abbreviation"),
        "utc_offset_seconds": payload.get("utc_offset_seconds"),
        "elevation": payload.get("elevation"),
        "generationtime_ms": payload.get("generationtime_ms"),
        "requested_variables": ",".join(DAILY_VARIABLES),
        "retrieved_at_utc": retrieved_at,
        "data_status": "PUBLIC_REANALYSIS_PROXY",
    }
    rows: list[dict[str, Any]] = []
    for index, observed_on in enumerate(observed_dates):
        for variable in DAILY_VARIABLES:
            value, quality = _numeric_value(daily[variable][index])
            if quality == "ok" and not _within_physical_range(variable, value):
                value, quality = float("nan"), "invalid"
            rows.append(
                {
                    "date": observed_on,
                    "variable": variable,
                    "value": value,
                    "unit": units[variable],
                    **base_metadata,
                    "quality_status": quality,
                }
            )

    result = pd.DataFrame(rows)
    result["date"] = pd.to_datetime(result["date"])
    return result
