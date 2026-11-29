"""Transparent historical climate summaries and illustrative exposure scoring."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

CLIMATE_VARIABLES = {
    "temperature_2m_mean": "Daily mean temperature",
    "temperature_2m_max": "Daily maximum temperature",
    "temperature_2m_min": "Daily minimum temperature",
    "precipitation_sum": "Daily precipitation sum",
    "et0_fao_evapotranspiration": "Reference evapotranspiration (ET₀)",
    "soil_moisture_0_to_100cm_mean": "Mean soil moisture (0–100 cm)",
}
WEATHER_COLUMNS = {"date", "variable", "value", "unit", "quality_status", "supplier_id"}


@dataclass(frozen=True)
class ClimateThresholds:
    """Configurable project assumptions; not agronomic or scientific limits."""

    hot_day_temperature_c: float = 35.0
    dry_day_precipitation_mm: float = 1.0
    hot_day_rate_for_max_score_pct: float = 20.0
    dry_day_rate_for_max_score_pct: float = 50.0
    low_status_below: float = 33.0
    elevated_status_from: float = 67.0

    def __post_init__(self) -> None:
        values = np.asarray(list(self.__dict__.values()), dtype=float)
        if not np.isfinite(values).all():
            raise ValueError("Climate thresholds must be finite numeric values.")
        if self.hot_day_rate_for_max_score_pct <= 0 or self.dry_day_rate_for_max_score_pct <= 0:
            raise ValueError("Score normalization rates must be positive.")
        if self.hot_day_rate_for_max_score_pct > 100 or self.dry_day_rate_for_max_score_pct > 100:
            raise ValueError("Score normalization rates cannot exceed 100%.")
        if not 0 <= self.low_status_below < self.elevated_status_from <= 100:
            raise ValueError("Status boundaries must be ordered within 0–100.")


DEFAULT_CLIMATE_THRESHOLDS = ClimateThresholds()


@dataclass(frozen=True)
class ClimateScoreWeights:
    """Weights for the provisional two-component score."""

    heat: float = 0.5
    dryness: float = 0.5

    def __post_init__(self) -> None:
        values = np.asarray([self.heat, self.dryness], dtype=float)
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError("Climate score weights must be finite and non-negative.")
        if not np.isclose(values.sum(), 1.0, atol=1e-9):
            raise ValueError("Climate score weights must sum to 1.0.")


DEFAULT_CLIMATE_SCORE_WEIGHTS = ClimateScoreWeights()


def _validate_weather(weather: pd.DataFrame) -> pd.DataFrame:
    missing = WEATHER_COLUMNS.difference(weather.columns)
    if missing:
        raise ValueError(f"Missing climate observation columns: {sorted(missing)}")
    data = weather.copy()
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["_value"] = pd.to_numeric(data["value"], errors="coerce")
    physically_valid = pd.Series(True, index=data.index)
    for variable in ("temperature_2m_mean", "temperature_2m_max", "temperature_2m_min"):
        mask = data["variable"].eq(variable)
        physically_valid.loc[mask] = data.loc[mask, "_value"].between(-100, 70)
    for variable in ("precipitation_sum", "et0_fao_evapotranspiration"):
        mask = data["variable"].eq(variable)
        physically_valid.loc[mask] = data.loc[mask, "_value"].ge(0)
    soil = data["variable"].eq("soil_moisture_0_to_100cm_mean")
    physically_valid.loc[soil] = data.loc[soil, "_value"].between(0, 1)
    data["_valid"] = (
        data["date"].notna()
        & np.isfinite(data["_value"].fillna(np.nan))
        & data["quality_status"].eq("ok")
        & physically_valid
    )
    return data


def _expected_days(start_date: str | date, end_date: str | date) -> int:
    start, end = pd.Timestamp(start_date).normalize(), pd.Timestamp(end_date).normalize()
    if start > end:
        raise ValueError("start_date must be on or before end_date.")
    return int((end - start).days + 1)


def validate_supplier_coordinate_match(
    suppliers: pd.DataFrame, weather: pd.DataFrame, tolerance: float = 1e-6
) -> None:
    """Raise if requested API coordinates do not match the identified supplier."""
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Coordinate tolerance must be finite and non-negative.")
    needed_suppliers = {"supplier_id", "latitude", "longitude"}
    needed_weather = {"supplier_id", "requested_latitude", "requested_longitude"}
    if needed_suppliers.difference(suppliers.columns) or needed_weather.difference(weather.columns):
        raise ValueError("Supplier and climate data must include IDs and coordinates.")
    coords = weather[["supplier_id", "requested_latitude", "requested_longitude"]].drop_duplicates()
    merged = coords.merge(suppliers[list(needed_suppliers)], on="supplier_id", how="left", validate="many_to_one")
    if merged[["latitude", "longitude"]].isna().any().any():
        raise ValueError("Climate data contains an unknown supplier_id.")
    lat_diff = (pd.to_numeric(merged["requested_latitude"]) - pd.to_numeric(merged["latitude"])).abs()
    lon_diff = (pd.to_numeric(merged["requested_longitude"]) - pd.to_numeric(merged["longitude"])).abs()
    if (lat_diff > tolerance).any() or (lon_diff > tolerance).any():
        raise ValueError("Climate request coordinates do not match supplier coordinates.")


def summarize_historical_indicators(
    weather: pd.DataFrame,
    suppliers: pd.DataFrame,
    start_date: str | date,
    end_date: str | date,
    min_completeness_pct: float = 80.0,
) -> pd.DataFrame:
    """Summarize mean, range, total, validity and completeness per supplier/variable."""
    expected = _expected_days(start_date, end_date)
    if not np.isfinite(min_completeness_pct) or not 0 <= min_completeness_pct <= 100:
        raise ValueError("min_completeness_pct must be finite and between 0 and 100.")
    data = _validate_weather(weather)
    validate_supplier_coordinate_match(suppliers, data)
    data = data[data["date"].between(pd.Timestamp(start_date), pd.Timestamp(end_date))]
    data = data[data["variable"].isin(CLIMATE_VARIABLES)]
    rows = []
    for supplier in suppliers.itertuples(index=False):
        for variable, label in CLIMATE_VARIABLES.items():
            group = data.loc[(data["supplier_id"] == supplier.supplier_id) & (data["variable"] == variable)]
            valid = group.loc[group["_valid"]].drop_duplicates("date", keep="last")["_value"]
            valid_dates = group.loc[group["_valid"]].drop_duplicates("date", keep="last")["date"]
            count = int(valid_dates.nunique())
            completeness = min(100.0, count / expected * 100)
            values = valid.to_numpy(dtype=float)
            eligible = completeness >= min_completeness_pct and count > 0
            rows.append({
                "supplier_id": supplier.supplier_id,
                "supplier_name": getattr(supplier, "supplier_name", supplier.supplier_id),
                "commodity": supplier.commodity,
                "region": supplier.region,
                "variable": variable,
                "indicator": label,
                "unit": group["unit"].dropna().iloc[0] if group["unit"].notna().any() else None,
                "expected_observations": expected,
                "valid_observations": count,
                "invalid_or_missing_observations": max(0, expected - count),
                "completeness_pct": completeness,
                "mean": float(np.mean(values)) if eligible else np.nan,
                "minimum": float(np.min(values)) if eligible else np.nan,
                "maximum": float(np.max(values)) if eligible else np.nan,
                "total": float(np.sum(values)) if eligible and variable in {"precipitation_sum", "et0_fao_evapotranspiration"} else np.nan,
                "summary_status": "available" if eligible else "insufficient_data",
            })
    return pd.DataFrame(rows)


def summarize_climate_by_season(
    weather: pd.DataFrame,
    suppliers: pd.DataFrame,
    start_date: str | date,
    end_date: str | date,
    min_completeness_pct: float = 80.0,
) -> pd.DataFrame:
    """Summarize meteorological seasons clipped to the requested date range."""
    start, end = pd.Timestamp(start_date).normalize(), pd.Timestamp(end_date).normalize()
    _expected_days(start, end)
    if not np.isfinite(min_completeness_pct) or not 0 <= min_completeness_pct <= 100:
        raise ValueError("min_completeness_pct must be finite and between 0 and 100.")
    data = _validate_weather(weather)
    validate_supplier_coordinate_match(suppliers, data)
    data = data[data["date"].between(start, end) & data["variable"].isin(CLIMATE_VARIABLES)]
    season_definitions = {
        "DJF": (12, 2), "MAM": (3, 5), "JJA": (6, 8), "SON": (9, 11),
    }
    rows = []
    for supplier in suppliers.itertuples(index=False):
        for variable in CLIMATE_VARIABLES:
            for year in range(start.year, end.year + 2):
                for season, (first_month, last_month) in season_definitions.items():
                    season_start = pd.Timestamp(year=year - 1 if season == "DJF" else year, month=first_month, day=1)
                    season_end = (pd.Timestamp(year=year, month=last_month, day=1) + pd.offsets.MonthEnd(1))
                    period_start, period_end = max(start, season_start), min(end, season_end)
                    if period_start > period_end:
                        continue
                    expected = int((period_end - period_start).days + 1)
                    group = data[(data["supplier_id"] == supplier.supplier_id) & (data["variable"] == variable)]
                    group = group[group["date"].between(period_start, period_end) & group["_valid"]]
                    group = group.drop_duplicates("date", keep="last")
                    values = group["_value"].to_numpy(dtype=float)
                    count = len(group)
                    completeness = min(100.0, count / expected * 100)
                    eligible = count > 0 and completeness >= min_completeness_pct
                    rows.append({
                        "supplier_id": supplier.supplier_id,
                        "supplier_name": getattr(supplier, "supplier_name", supplier.supplier_id),
                        "commodity": supplier.commodity,
                        "region": supplier.region,
                        "season_year": year,
                        "season": season,
                        "variable": variable,
                        "unit": group["unit"].dropna().iloc[0] if group["unit"].notna().any() else None,
                        "expected_observations": expected,
                        "valid_observations": count,
                        "completeness_pct": completeness,
                        "mean": float(np.mean(values)) if eligible else np.nan,
                        "minimum": float(np.min(values)) if eligible else np.nan,
                        "maximum": float(np.max(values)) if eligible else np.nan,
                        "total": float(np.sum(values)) if eligible and variable in {"precipitation_sum", "et0_fao_evapotranspiration"} else np.nan,
                        "summary_status": "available" if eligible else "insufficient_data",
                    })
    return pd.DataFrame(rows)


def calculate_historical_trends(
    weather: pd.DataFrame,
    start_date: str | date,
    end_date: str | date,
    min_observations: int = 30,
    min_completeness_pct: float = 80.0,
) -> pd.DataFrame:
    """Estimate descriptive linear trend in indicator units per year."""
    expected = _expected_days(start_date, end_date)
    if min_observations < 2:
        raise ValueError("min_observations must be at least 2.")
    if not np.isfinite(min_completeness_pct) or not 0 <= min_completeness_pct <= 100:
        raise ValueError("min_completeness_pct must be finite and between 0 and 100.")
    data = _validate_weather(weather)
    data = data[data["date"].between(pd.Timestamp(start_date), pd.Timestamp(end_date))]
    rows = []
    for (supplier_id, variable), group in data[data["variable"].isin(CLIMATE_VARIABLES)].groupby(["supplier_id", "variable"], sort=True):
        valid = group.loc[group["_valid"]].drop_duplicates("date", keep="last").sort_values("date")
        completeness = min(100.0, len(valid) / expected * 100)
        enough = len(valid) >= min_observations and completeness >= min_completeness_pct
        slope = np.polyfit(valid["date"].astype("int64") / 86_400_000_000_000, valid["_value"], 1)[0] * 365.2425 if enough else np.nan
        rows.append({
            "supplier_id": supplier_id,
            "variable": variable,
            "unit": valid["unit"].iloc[0] if len(valid) else None,
            "valid_observations": len(valid),
            "completeness_pct": completeness,
            "slope_per_year": float(slope) if enough else np.nan,
            "trend_status": "historical_descriptive" if enough else "insufficient_data",
            "warning": "Historical linear summary only; not a future climate forecast.",
        })
    return pd.DataFrame(rows)


def compare_reference_period(
    weather: pd.DataFrame,
    selected_start: str | date,
    selected_end: str | date,
    reference_start: str | date,
    reference_end: str | date,
    min_completeness_pct: float = 80.0,
) -> pd.DataFrame:
    """Compare indicator means across explicit, independent periods."""
    if not np.isfinite(min_completeness_pct) or not 0 <= min_completeness_pct <= 100:
        raise ValueError("min_completeness_pct must be finite and between 0 and 100.")
    selected_n = _expected_days(selected_start, selected_end)
    reference_n = _expected_days(reference_start, reference_end)
    if pd.Timestamp(selected_start) <= pd.Timestamp(reference_end) and pd.Timestamp(reference_start) <= pd.Timestamp(selected_end):
        raise ValueError("Selected and reference periods must not overlap.")
    data = _validate_weather(weather)
    data = data[data["variable"].isin(CLIMATE_VARIABLES)]
    records = []
    keys = data[["supplier_id", "variable"]].drop_duplicates().itertuples(index=False, name=None)
    for supplier_id, variable in keys:
        group = data[(data["supplier_id"] == supplier_id) & (data["variable"] == variable)]
        means = []
        counts = []
        for start, end, expected in ((selected_start, selected_end, selected_n), (reference_start, reference_end, reference_n)):
            subset = group[(group["date"] >= pd.Timestamp(start)) & (group["date"] <= pd.Timestamp(end)) & group["_valid"]].drop_duplicates("date", keep="last")
            counts.append(len(subset))
            means.append(float(subset["_value"].mean()) if len(subset) / expected * 100 >= min_completeness_pct and len(subset) else np.nan)
        available = np.isfinite(means).all()
        records.append({
            "supplier_id": supplier_id, "variable": variable,
            "unit": group["unit"].dropna().iloc[0] if group["unit"].notna().any() else None,
            "selected_mean": means[0], "reference_mean": means[1],
            "difference": means[0] - means[1] if available else np.nan,
            "selected_observations": counts[0], "reference_observations": counts[1],
            "comparison_status": "available" if available else "insufficient_data",
        })
    return pd.DataFrame(records)


def calculate_climate_exposure_scores(
    weather: pd.DataFrame,
    suppliers: pd.DataFrame,
    start_date: str | date,
    end_date: str | date,
    thresholds: ClimateThresholds = DEFAULT_CLIMATE_THRESHOLDS,
    weights: ClimateScoreWeights = DEFAULT_CLIMATE_SCORE_WEIGHTS,
    min_completeness_pct: float = 80.0,
) -> pd.DataFrame:
    """Calculate an illustrative score from hot-day and low-rain-day rates.

    Each component is normalized linearly to 0–100 at its configurable rate;
    the score is their equally weighted mean. It is unavailable if either
    indicator lacks the configured minimum coverage.
    """
    expected = _expected_days(start_date, end_date)
    if not np.isfinite(min_completeness_pct) or not 0 <= min_completeness_pct <= 100:
        raise ValueError("min_completeness_pct must be finite and between 0 and 100.")
    data = _validate_weather(weather)
    validate_supplier_coordinate_match(suppliers, data)
    data = data[data["date"].between(pd.Timestamp(start_date), pd.Timestamp(end_date))]
    rows = []
    for supplier in suppliers.itertuples(index=False):
        group = data[data["supplier_id"] == supplier.supplier_id]
        component_data = []
        for variable, threshold, scale, high_side in (
            ("temperature_2m_max", thresholds.hot_day_temperature_c, thresholds.hot_day_rate_for_max_score_pct, True),
            ("precipitation_sum", thresholds.dry_day_precipitation_mm, thresholds.dry_day_rate_for_max_score_pct, False),
        ):
            series = group[(group["variable"] == variable) & group["_valid"]].drop_duplicates("date", keep="last")["_value"]
            completeness = min(100.0, len(series) / expected * 100)
            rate_pct = float((series >= threshold).mean() * 100) if high_side and len(series) else (
                float((series <= threshold).mean() * 100) if len(series) else np.nan
            )
            component = min(100.0, rate_pct / scale * 100) if np.isfinite(rate_pct) else np.nan
            component_data.append((completeness, rate_pct, component))
        eligible = all(item[0] >= min_completeness_pct for item in component_data)
        score = float(weights.heat * component_data[0][2] + weights.dryness * component_data[1][2]) if eligible else np.nan
        status = (
            "low" if score < thresholds.low_status_below else
            "elevated" if score >= thresholds.elevated_status_from else "moderate"
        ) if eligible else "unavailable"
        rows.append({
            "supplier_id": supplier.supplier_id,
            "supplier_name": getattr(supplier, "supplier_name", supplier.supplier_id),
            "commodity": supplier.commodity, "region": supplier.region,
            "hot_day_rate_pct": component_data[0][1], "hot_day_component": component_data[0][2],
            "dry_day_rate_pct": component_data[1][1], "dry_day_component": component_data[1][2],
            "heat_weight": weights.heat, "dryness_weight": weights.dryness,
            "heat_contribution": weights.heat * component_data[0][2] if eligible else np.nan,
            "dryness_contribution": weights.dryness * component_data[1][2] if eligible else np.nan,
            "temperature_completeness_pct": component_data[0][0],
            "precipitation_completeness_pct": component_data[1][0],
            "climate_exposure_score": score, "exposure_status": status,
            "score_status": "provisional" if eligible else "insufficient_data",
            "score_method": "Weighted sum of normalized hot-day and dry-day rates; provisional project assumption.",
        })
    return pd.DataFrame(rows)
