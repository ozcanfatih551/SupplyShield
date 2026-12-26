"""Streamlit page for historical climate intelligence at synthetic locations."""

from datetime import date, timedelta

import pandas as pd
import pydeck as pdk
import streamlit as st

from supplyshield.analytics.climate_exposure import (
    CLIMATE_VARIABLES,
    calculate_climate_exposure_scores,
    calculate_historical_trends,
    compare_reference_period,
    summarize_climate_by_season,
    summarize_historical_indicators,
)
from supplyshield.data_sources import request_budget
from supplyshield.data_sources.open_meteo import (
    MAX_REQUEST_DAYS,
    WeatherDataError,
    fetch_historical_weather,
    load_synthetic_suppliers,
)
from supplyshield.pages.export import to_labelled_csv


@st.cache_data(ttl=21_600, max_entries=12)
def _fetch_weather_cached(latitude: float, longitude: float, start: str, end: str) -> pd.DataFrame:
    """Cache an API response for six hours by coordinate and date range.

    Streamlit runs this body only on a cache miss, so cached results are free.
    """
    request_budget.CLIMATE_BUDGET.spend(request_budget.estimate_api_calls(start, end))
    return fetch_historical_weather(latitude, longitude, start, end)


def _load_portfolio_weather(
    suppliers: pd.DataFrame, start: date, end: date
) -> tuple[pd.DataFrame, list[str]]:
    frames: list[pd.DataFrame] = []
    errors: list[str] = []
    for supplier in suppliers.itertuples(index=False):
        try:
            climate = _fetch_weather_cached(
                float(supplier.latitude), float(supplier.longitude), start.isoformat(), end.isoformat()
            )
            climate = climate.assign(
                supplier_id=supplier.supplier_id,
                supplier_name=supplier.supplier_name,
                commodity=supplier.commodity,
                region=supplier.region,
            )
            frames.append(climate)
        except (WeatherDataError, ValueError) as exc:
            errors.append(f"{supplier.supplier_name} ({supplier.region}): {exc}")
    return (pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()), errors


def _render_map(suppliers: pd.DataFrame, scores: pd.DataFrame) -> None:
    map_data = suppliers.merge(
        scores[["supplier_id", "exposure_status", "climate_exposure_score"]],
        on="supplier_id", how="left", validate="one_to_one",
    )
    colors = {
        "low": [46, 125, 50, 210],
        "moderate": [245, 166, 35, 220],
        "elevated": [198, 40, 40, 220],
        "unavailable": [120, 130, 140, 180],
    }
    map_data["exposure_status"] = map_data["exposure_status"].fillna("unavailable")
    map_data["color"] = map_data["exposure_status"].map(colors).apply(
        lambda value: value if isinstance(value, list) else colors["unavailable"]
    )
    map_data["tooltip"] = map_data.apply(
        lambda row: f"{row['supplier_name']} · {row['commodity']} · {row['region']} · "
        f"{row['exposure_status']} · score {row['climate_exposure_score']}", axis=1,
    )
    view = pdk.ViewState(
        latitude=float(map_data["latitude"].mean()),
        longitude=float(map_data["longitude"].mean()), zoom=4.5, pitch=0,
    )
    layer = pdk.Layer(
        "ScatterplotLayer", data=map_data, get_position="[longitude, latitude]",
        get_fill_color="color", get_line_color=[35, 40, 45], get_radius=16_000,
        line_width_min_pixels=1, stroked=True, filled=True, pickable=True,
    )
    st.pydeck_chart(
        pdk.Deck(layers=[layer], initial_view_state=view, tooltip={"text": "{tooltip}"}),
        height=440,
        alt="Synthetic supplier coordinates colored by historical climate exposure status",
    )
    st.markdown(
        "🟢 Low &nbsp;&nbsp; 🟠 Moderate &nbsp;&nbsp; 🔴 Elevated &nbsp;&nbsp; ⚪ Unavailable",
        help="Status colors reflect only the illustrative historical exposure score.",
    )


def render() -> None:
    st.title("Climate intelligence")
    st.caption("Historical climate indicators for synthetic supplier locations")
    st.warning(
        "Supplier identities, regions, and coordinates are synthetic demonstration data, "
        "not real company locations. Open-Meteo reanalysis is an environmental proxy, not a "
        "measure of crop yield, supplier performance, disruption, or financial loss.",
        title="Research prototype",
    )

    suppliers = load_synthetic_suppliers()
    latest_safe_date = date.today() - timedelta(days=5)
    default_end = latest_safe_date
    default_start = default_end - timedelta(days=364)
    with st.form("climate_analysis_form"):
        selected_supplier = st.selectbox(
            "Supplier location",
            suppliers["supplier_id"].tolist(),
            format_func=lambda supplier_id: (
                f"{suppliers.loc[suppliers['supplier_id'].eq(supplier_id), 'supplier_name'].iloc[0]} — "
                f"{suppliers.loc[suppliers['supplier_id'].eq(supplier_id), 'region'].iloc[0]}"
            ),
            key="climate_supplier_id",
        )
        selected_dates = st.date_input(
            "Selected historical period",
            value=(default_start, default_end),
            min_value=date(1940, 1, 1),
            max_value=latest_safe_date,
            key="climate_date_range",
        )
        submitted = st.form_submit_button("Load climate history for all demo suppliers", type="primary")

    if submitted:
        if not isinstance(selected_dates, tuple) or len(selected_dates) != 2:
            st.error("Select both a start date and an end date.")
            return
        selected_start, selected_end = selected_dates
        if selected_start > selected_end:
            st.error("The selected start date must be on or before the end date.")
            return
        period_days = (selected_end - selected_start).days + 1
        if period_days * 2 > MAX_REQUEST_DAYS:
            st.error(
                "The selected period and its equal-length reference period must total "
                f"no more than {MAX_REQUEST_DAYS} days."
            )
            return
        reference_start = selected_start - timedelta(days=period_days)
        reference_end = selected_start - timedelta(days=1)
        if reference_start < date(1940, 1, 1):
            st.error("The selected period must leave an equal-length reference period beginning in 1940 or later.")
            return
        request_start = reference_start
        try:
            with st.spinner("Retrieving historical climate data for the synthetic locations…"):
                weather, errors = _load_portfolio_weather(suppliers, request_start, selected_end)
        except request_budget.DailyLimitReached:
            st.warning(
                "This demo has reached its shared daily limit for new weather data. "
                "Try a shorter period, or come back after 00:00 UTC. "
                "The other pages still work.",
                title="Daily weather limit reached",
            )
            return
        st.session_state.pop("climate_link", None)
        st.session_state["climate_analysis"] = {
            "weather": weather,
            "errors": errors,
            "selected_start": selected_start.isoformat(),
            "selected_end": selected_end.isoformat(),
            "reference_start": reference_start.isoformat(),
            "reference_end": reference_end.isoformat(),
        }

    analysis = st.session_state.get("climate_analysis")
    if not analysis:
        st.info("Choose a supplier and date range, then load the historical series to begin.")
        return
    if (
        isinstance(selected_dates, tuple)
        and len(selected_dates) == 2
        and (selected_dates[0].isoformat(), selected_dates[1].isoformat())
        != (analysis["selected_start"], analysis["selected_end"])
    ):
        st.info("The selected period has changed. Load climate history again to refresh the analysis.")
        return
    if analysis["weather"].empty:
        st.error("No climate series could be loaded. Check the API error details below.")
        for message in analysis["errors"]:
            st.write(f"- {message}")
        return

    weather = analysis["weather"].copy()
    start, end = analysis["selected_start"], analysis["selected_end"]
    reference_start, reference_end = analysis["reference_start"], analysis["reference_end"]
    st.caption(
        f"Selected: {start} to {end} · Reference: {reference_start} to {reference_end} "
        "(immediately preceding period of equal length)"
    )
    for message in analysis["errors"]:
        st.warning(message, title="Location data unavailable")

    selected = suppliers.loc[suppliers["supplier_id"].eq(selected_supplier)].iloc[0]
    selected_weather = weather.loc[weather["supplier_id"].eq(selected_supplier)]
    if selected_weather.empty:
        st.warning("No observations loaded for the selected supplier location.")
        return

    selected_weather = selected_weather[
        pd.to_datetime(selected_weather["date"]).between(pd.Timestamp(reference_start), pd.Timestamp(end))
    ]
    summaries = summarize_historical_indicators(
        weather, suppliers, start, end, min_completeness_pct=80.0
    )
    seasonal = summarize_climate_by_season(
        weather, suppliers, start, end, min_completeness_pct=80.0
    )
    trends = calculate_historical_trends(weather, start, end, min_observations=30)
    comparisons = compare_reference_period(
        weather, start, end, reference_start, reference_end, min_completeness_pct=80.0
    )
    scores = calculate_climate_exposure_scores(
        weather, suppliers, start, end, min_completeness_pct=80.0
    )
    reference_scores = calculate_climate_exposure_scores(
        weather, suppliers, reference_start, reference_end, min_completeness_pct=80.0
    )

    st.session_state["climate_link"] = {
        "scores": scores,
        "start": start,
        "end": end,
        "days": (date.fromisoformat(end) - date.fromisoformat(start)).days + 1,
    }
    st.success("These exposure scores can now be used on the Supplier risk page.")

    st.subheader("Historical indicators")
    st.caption(f"Selected synthetic supplier: {selected['supplier_name']} · {selected['commodity']} · {selected['region']}")
    available_variables = [variable for variable in CLIMATE_VARIABLES if variable in selected_weather["variable"].unique()]
    variable = st.selectbox(
        "Indicator", available_variables,
        format_func=lambda value: CLIMATE_VARIABLES[value], key="climate_indicator",
    )
    series = selected_weather.loc[
        selected_weather["variable"].eq(variable) & selected_weather["quality_status"].eq("ok"),
        ["date", "value"],
    ].dropna(subset=["value"])
    if series.empty:
        st.warning("There are no valid observations for this indicator in the selected range.")
    else:
        unit = selected_weather.loc[selected_weather["variable"].eq(variable), "unit"].iloc[0]
        st.line_chart(series, x="date", y="value", y_label=unit, alt=f"{CLIMATE_VARIABLES[variable]} at selected synthetic location")

    selected_summary = summaries.loc[summaries["supplier_id"].eq(selected_supplier)]
    selected_trend = trends.loc[trends["supplier_id"].eq(selected_supplier)]
    selected_comparison = comparisons.loc[comparisons["supplier_id"].eq(selected_supplier)]
    selected_score = scores.loc[scores["supplier_id"].eq(selected_supplier)].iloc[0]
    reference_score = reference_scores.loc[reference_scores["supplier_id"].eq(selected_supplier)].iloc[0]
    completeness = selected_summary[["indicator", "unit", "valid_observations", "expected_observations", "completeness_pct", "summary_status"]]
    st.subheader("Indicator summary and data completeness")
    st.dataframe(completeness, hide_index=True, alt="Valid observations and completeness by climate indicator")
    if selected_summary["summary_status"].eq("insufficient_data").any():
        st.warning("Some summaries are hidden because data completeness is below 80%.", title="Incomplete history")

    st.subheader("Selected period compared with the reference period")
    comparison_table = selected_comparison.merge(
        selected_trend[["variable", "slope_per_year", "trend_status"]], on="variable", how="left"
    ).merge(selected_summary[["variable", "indicator"]], on="variable", how="left")
    st.dataframe(
        comparison_table[["indicator", "unit", "reference_mean", "selected_mean", "difference", "slope_per_year", "comparison_status", "trend_status"]],
        hide_index=True, alt="Climate indicator means compared with the preceding equal-length period",
    )
    st.caption("Trend is a descriptive historical linear slope in the indicator's unit per year. It is not a forecast.")

    st.subheader("Seasonal summaries")
    selected_seasons = seasonal.loc[seasonal["supplier_id"].eq(selected_supplier)]
    selected_seasons = selected_seasons.merge(
        pd.DataFrame({"variable": list(CLIMATE_VARIABLES), "indicator": list(CLIMATE_VARIABLES.values())}),
        on="variable", how="left",
    )
    st.dataframe(
        selected_seasons[["season_year", "season", "indicator", "unit", "mean", "valid_observations", "expected_observations", "completeness_pct", "summary_status"]],
        hide_index=True, alt="Seasonal climate indicator summaries and data completeness for the selected synthetic supplier",
    )

    st.subheader("Supplier climate exposure summary")
    if selected_score["score_status"] == "provisional":
        delta = (
            selected_score["climate_exposure_score"] - reference_score["climate_exposure_score"]
            if reference_score["score_status"] == "provisional" else None
        )
        st.metric(
            "Provisional climate exposure",
            f"{selected_score['climate_exposure_score']:.0f}/100",
            f"{delta:+.0f} vs reference" if delta is not None else None,
            delta_description=selected_score["exposure_status"],
            border=True,
        )
        if delta is not None:
            heat_delta = selected_score["heat_contribution"] - reference_score["heat_contribution"]
            dryness_delta = selected_score["dryness_contribution"] - reference_score["dryness_contribution"]
            main_driver = "heat" if abs(heat_delta) >= abs(dryness_delta) else "dryness"
            st.caption(
                f"Change vs reference is {delta:+.1f} points. Largest component movement: {main_driver} "
                f"({heat_delta:+.1f} heat contribution; {dryness_delta:+.1f} dryness contribution)."
            )
    else:
        st.warning("Exposure score unavailable: temperature and precipitation each need at least 80% valid observations.", title="Insufficient score inputs")
    st.caption(
        "Provisional project assumption: hot days (daily maximum ≥35 °C) and dry days (daily precipitation ≤1 mm) "
        "are each normalized linearly to 0–100 at 20% and 50% of days, then averaged equally. "
        "Thresholds are configurable in the analytics module and are not scientific impact limits."
    )
    st.dataframe(
        scores[["supplier_name", "commodity", "region", "hot_day_rate_pct", "hot_day_component", "heat_weight", "heat_contribution", "dry_day_rate_pct", "dry_day_component", "dryness_weight", "dryness_contribution", "climate_exposure_score", "exposure_status", "score_status"]],
        hide_index=True, alt="Climate exposure score and its hot-day and dry-day contributions by synthetic supplier",
    )

    at_cap = int(scores["dry_day_component"].ge(100).sum())
    if at_cap:
        st.info(
            f"The dry-day component is at its 100-point maximum for {at_cap} of {len(scores)} locations. "
            "It cannot separate those locations from each other, so differences come from hot days.",
            title="Dry-day component at maximum",
        )
    st.download_button(
        "Download climate exposure (CSV)",
        to_labelled_csv(
            scores, period_start=start, period_end=end, weather_source="Open-Meteo Historical Weather API"
        ),
        file_name="supplyshield_climate_exposure.csv",
        mime="text/csv",
        key="download_climate",
    )

    st.subheader("Synthetic supplier map")
    st.caption("Coordinates come only from the synthetic demo CSV. They do not represent real supplier locations.")
    _render_map(suppliers, scores)

    st.subheader("Source and methodology")
    metadata_columns = ["source", "dataset", "requested_latitude", "requested_longitude", "grid_latitude", "grid_longitude", "start_date", "end_date", "retrieved_at_utc", "data_status"]
    metadata = selected_weather[metadata_columns].drop_duplicates().iloc[0].to_dict()
    st.json(metadata)
    st.info(
        "Open-Meteo Historical Weather API daily variables: mean/maximum/minimum temperature (°C), "
        "precipitation sum (mm), reference evapotranspiration ET₀ (mm), and mean 0–100 cm soil moisture (m³/m³). "
        "Missing/invalid values are "
        "retained by the source layer and excluded from calculations, never replaced with zero.",
        title="Data limitations",
    )


if __name__ == "__main__":
    render()
