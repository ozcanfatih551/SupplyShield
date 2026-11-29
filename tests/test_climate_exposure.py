import numpy as np
import pandas as pd
import pytest

from supplyshield.analytics.climate_exposure import (
    ClimateScoreWeights,
    ClimateThresholds,
    calculate_climate_exposure_scores,
    calculate_historical_trends,
    compare_reference_period,
    summarize_climate_by_season,
    summarize_historical_indicators,
    validate_supplier_coordinate_match,
)

VARIABLES = {
    "temperature_2m_mean": ("°C", 25.0),
    "temperature_2m_max": ("°C", 35.0),
    "temperature_2m_min": ("°C", 15.0),
    "precipitation_sum": ("mm", 1.0),
    "et0_fao_evapotranspiration": ("mm", 4.0),
    "soil_moisture_0_to_100cm_mean": ("m³/m³", 0.2),
}


def suppliers():
    return pd.DataFrame([{
        "supplier_id": "SYN-1", "supplier_name": "Synthetic Supplier",
        "commodity": "Potato", "region": "Demo region", "latitude": 39.0, "longitude": 32.0,
    }])


def weather(days=4, missing=False):
    rows = []
    for day in range(days):
        for variable, (unit, value) in VARIABLES.items():
            quality = "missing" if missing and day == days - 1 else "ok"
            rows.append({
                "supplier_id": "SYN-1", "date": pd.Timestamp("2025-01-01") + pd.Timedelta(days=day),
                "variable": variable,
                "value": value + day * 0.01 if variable == "soil_moisture_0_to_100cm_mean" else value + day,
                "unit": unit,
                "quality_status": quality, "requested_latitude": 39.0,
                "requested_longitude": 32.0,
            })
    return pd.DataFrame(rows)


def test_summary_reports_validity_completeness_and_units():
    result = summarize_historical_indicators(weather(), suppliers(), "2025-01-01", "2025-01-04")
    max_temp = result.loc[result["variable"].eq("temperature_2m_max")].iloc[0]
    assert max_temp["mean"] == pytest.approx(36.5)
    assert max_temp.unit == "°C"
    assert max_temp.completeness_pct == 100
    assert max_temp.summary_status == "available"


def test_summary_uses_only_the_requested_period():
    data = weather(days=4)
    result = summarize_historical_indicators(data, suppliers(), "2025-01-03", "2025-01-04")
    max_temp = result.loc[result["variable"].eq("temperature_2m_max")].iloc[0]
    assert max_temp["mean"] == pytest.approx(37.5)
    assert max_temp.expected_observations == 2


def test_et0_and_soil_moisture_summaries_are_available():
    result = summarize_historical_indicators(weather(), suppliers(), "2025-01-01", "2025-01-04")
    et0 = result.loc[result["variable"].eq("et0_fao_evapotranspiration")].iloc[0]
    soil = result.loc[result["variable"].eq("soil_moisture_0_to_100cm_mean")].iloc[0]
    assert et0["total"] == pytest.approx(22)
    assert et0.unit == "mm"
    assert soil["mean"] == pytest.approx(0.215)
    assert soil.unit == "m³/m³"


def test_missing_and_invalid_values_reduce_completeness_without_zero_fill():
    data = weather(days=4, missing=True)
    data["value"] = data["value"].astype(object)
    data.loc[(data["date"] == pd.Timestamp("2025-01-03")) & data["variable"].eq("temperature_2m_max"), "value"] = "bad"
    result = summarize_historical_indicators(data, suppliers(), "2025-01-01", "2025-01-04", 80)
    temp = result.loc[result["variable"].eq("temperature_2m_max")].iloc[0]
    assert temp.valid_observations == 2
    assert temp.completeness_pct == 50
    assert pd.isna(temp["mean"])
    assert temp.summary_status == "insufficient_data"


def test_empty_observations_produce_insufficient_data_rows():
    data = weather().iloc[0:0]
    result = summarize_historical_indicators(data, suppliers(), "2025-01-01", "2025-01-04")
    assert len(result) == len(VARIABLES)
    assert result["summary_status"].eq("insufficient_data").all()
    assert result["valid_observations"].eq(0).all()


def test_coordinate_mismatch_is_rejected():
    data = weather()
    data["requested_latitude"] = 40
    with pytest.raises(ValueError, match="coordinates"):
        validate_supplier_coordinate_match(suppliers(), data)


def test_trend_and_equal_length_reference_period_comparison():
    data = weather(days=4)
    trend = calculate_historical_trends(data, "2025-01-01", "2025-01-04", min_observations=4)
    temp_trend = trend.loc[trend["variable"].eq("temperature_2m_max")].iloc[0]
    assert temp_trend.trend_status == "historical_descriptive"
    assert temp_trend.slope_per_year > 0
    comparison = compare_reference_period(
        data, "2025-01-03", "2025-01-04", "2025-01-01", "2025-01-02", 100
    )
    temp_comparison = comparison.loc[comparison["variable"].eq("temperature_2m_max")].iloc[0]
    assert temp_comparison.comparison_status == "available"
    assert temp_comparison.selected_mean - temp_comparison.reference_mean == pytest.approx(2)


def test_overlapping_reference_periods_are_rejected():
    with pytest.raises(ValueError, match="must not overlap"):
        compare_reference_period(weather(), "2025-01-02", "2025-01-04", "2025-01-01", "2025-01-02")


def test_score_boundary_values_and_explainable_components():
    data = weather(days=2)
    data.loc[data["variable"].eq("temperature_2m_max"), "value"] = 35
    data.loc[data["variable"].eq("precipitation_sum"), "value"] = 1
    result = calculate_climate_exposure_scores(
        data, suppliers(), "2025-01-01", "2025-01-02", min_completeness_pct=100
    ).iloc[0]
    assert result.hot_day_component == 100
    assert result.dry_day_component == 100
    assert result.climate_exposure_score == 100
    assert result.exposure_status == "elevated"
    assert result.score_status == "provisional"
    assert result.heat_contribution + result.dryness_contribution == pytest.approx(100)


def test_score_weighting_and_zero_boundary():
    data = weather(days=4)
    data.loc[data["variable"].eq("temperature_2m_max"), "value"] = [35, 20, 20, 20]
    data.loc[data["variable"].eq("precipitation_sum"), "value"] = 2
    score = calculate_climate_exposure_scores(
        data, suppliers(), "2025-01-01", "2025-01-04", weights=ClimateScoreWeights(0.7, 0.3),
        min_completeness_pct=100,
    ).iloc[0]
    assert score.hot_day_component == 100
    assert score.dry_day_component == 0
    assert score.heat_contribution == pytest.approx(70)
    assert score.dryness_contribution == 0
    assert score.climate_exposure_score == pytest.approx(70)


def test_non_finite_observation_is_not_scored_as_zero_risk():
    data = weather(days=4)
    mask = data["variable"].eq("temperature_2m_max")
    data.loc[mask, "value"] = [float("inf"), 20, 20, 20]
    result = calculate_climate_exposure_scores(
        data, suppliers(), "2025-01-01", "2025-01-04", min_completeness_pct=80
    ).iloc[0]
    assert result.temperature_completeness_pct == 75
    assert np.isnan(result.climate_exposure_score)
    assert result.score_status == "insufficient_data"


def test_physically_invalid_soil_and_precipitation_values_are_excluded():
    data = weather(days=2)
    data.loc[data["variable"].eq("soil_moisture_0_to_100cm_mean"), "value"] = 1.5
    data.loc[data["variable"].eq("precipitation_sum"), "value"] = -1
    result = summarize_historical_indicators(data, suppliers(), "2025-01-01", "2025-01-02", 0)
    invalid = result[result["variable"].isin(["soil_moisture_0_to_100cm_mean", "precipitation_sum"])]
    assert invalid["valid_observations"].eq(0).all()
    assert invalid["summary_status"].eq("insufficient_data").all()


def test_score_is_unavailable_when_required_indicators_are_incomplete():
    result = calculate_climate_exposure_scores(
        weather(days=4, missing=True), suppliers(), "2025-01-01", "2025-01-04", min_completeness_pct=80
    ).iloc[0]
    assert np.isnan(result.climate_exposure_score)
    assert result.exposure_status == "unavailable"
    assert result.score_status == "insufficient_data"


def test_score_threshold_configuration_and_invalid_thresholds():
    thresholds = ClimateThresholds(hot_day_temperature_c=30, dry_day_precipitation_mm=0.5)
    result = calculate_climate_exposure_scores(
        weather(days=2), suppliers(), "2025-01-01", "2025-01-02", thresholds,
        min_completeness_pct=100,
    )
    assert result.loc[0, "hot_day_rate_pct"] == 100
    with pytest.raises(ValueError, match="finite"):
        ClimateThresholds(hot_day_temperature_c=float("inf"))


def test_climate_weights_must_be_valid_and_sum_to_one():
    assert ClimateScoreWeights(heat=0.7, dryness=0.3).heat == pytest.approx(0.7)
    with pytest.raises(ValueError, match="sum to 1.0"):
        ClimateScoreWeights(heat=0.6, dryness=0.3)
    with pytest.raises(ValueError, match="finite"):
        ClimateScoreWeights(heat=float("inf"), dryness=0)


def test_trend_with_short_date_range_is_reported_as_insufficient():
    result = calculate_historical_trends(weather(days=2), "2025-01-01", "2025-01-02", min_observations=30)
    assert result["trend_status"].eq("insufficient_data").all()


def test_trend_requires_minimum_completeness():
    data = weather(days=4)
    data.loc[data["date"].isin([pd.Timestamp("2025-01-03"), pd.Timestamp("2025-01-04")]), "quality_status"] = "missing"
    result = calculate_historical_trends(data, "2025-01-01", "2025-01-04", min_observations=2)
    assert result["completeness_pct"].eq(50).all()
    assert result["trend_status"].eq("insufficient_data").all()


def test_seasonal_summaries_aggregate_by_season_and_report_completeness():
    data = weather(days=4)
    result = summarize_climate_by_season(data, suppliers(), "2025-01-01", "2025-01-04", 100)
    january = result.loc[(result["season"] == "DJF") & result["variable"].eq("temperature_2m_mean")].iloc[0]
    assert january.season_year == 2025
    assert january["mean"] == pytest.approx(26.5)
    assert january.valid_observations == 4
    assert january.completeness_pct == 100
