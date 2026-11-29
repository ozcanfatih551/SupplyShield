from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest
import requests

from supplyshield.data_sources import open_meteo


def payload():
    return {
        "latitude": 39.75,
        "longitude": 37.0,
        "timezone": "Europe/Istanbul",
        "utc_offset_seconds": 10800,
        "daily": {
            "time": ["2025-06-01", "2025-06-02"],
            "temperature_2m_mean": [24.0, 24.5],
            "temperature_2m_max": [30.5, 31.0],
            "temperature_2m_min": [18.0, None],
            "precipitation_sum": [0.0, 2.4],
            "et0_fao_evapotranspiration": [5.2, 5.4],
            "soil_moisture_0_to_100cm_mean": [0.22, 0.21],
        },
        "daily_units": {
            "temperature_2m_mean": "°C",
            "temperature_2m_max": "°C",
            "temperature_2m_min": "°C",
            "precipitation_sum": "mm",
            "et0_fao_evapotranspiration": "mm",
            "soil_moisture_0_to_100cm_mean": "m³/m³",
        },
    }


def mocked_response(data=None):
    response = Mock()
    response.json.return_value = payload() if data is None else data
    response.raise_for_status.return_value = None
    return response


def test_fetch_returns_long_form_dataframe_and_metadata(monkeypatch):
    request = Mock(return_value=mocked_response())
    monkeypatch.setattr(open_meteo.requests, "get", request)

    result = open_meteo.fetch_historical_weather(39.75, 37.02, "2025-06-01", "2025-06-02")

    assert isinstance(result, pd.DataFrame)
    assert len(result) == 12
    assert set(result["variable"]) == set(open_meteo.DAILY_VARIABLES)
    assert set(result["source"]) == {"Open-Meteo Historical Weather API"}
    assert set(result["requested_latitude"]) == {39.75}
    assert result["requested_variables"].notna().all()
    assert set(result["grid_longitude"]) == {37.0}
    assert result["retrieved_at_utc"].notna().all()
    assert request.call_args.kwargs["timeout"] == open_meteo.REQUEST_TIMEOUT_SECONDS
    assert request.call_args.kwargs["params"]["daily"] == ",".join(open_meteo.DAILY_VARIABLES)


def test_missing_observation_is_retained_and_flagged(monkeypatch):
    monkeypatch.setattr(open_meteo.requests, "get", Mock(return_value=mocked_response()))

    result = open_meteo.fetch_historical_weather(39.75, 37.02, "2025-06-01", "2025-06-02")
    missing = result[
        (result["date"] == pd.Timestamp("2025-06-02"))
        & (result["variable"] == "temperature_2m_min")
    ].iloc[0]

    assert pd.isna(missing["value"])
    assert missing["quality_status"] == "missing"


def test_invalid_observation_is_retained_and_flagged(monkeypatch):
    data = payload()
    data["daily"]["temperature_2m_max"][0] = "not-a-number"
    monkeypatch.setattr(open_meteo.requests, "get", Mock(return_value=mocked_response(data)))

    result = open_meteo.fetch_historical_weather(39.75, 37.02, "2025-06-01", "2025-06-02")
    invalid = result[(result["date"] == pd.Timestamp("2025-06-01")) & (result["variable"] == "temperature_2m_max")].iloc[0]

    assert np.isnan(invalid["value"])
    assert invalid["quality_status"] == "invalid"


def test_out_of_range_observations_are_flagged_invalid(monkeypatch):
    data = payload()
    data["daily"]["temperature_2m_mean"][0] = 100
    data["daily"]["precipitation_sum"][0] = -0.1
    data["daily"]["soil_moisture_0_to_100cm_mean"][0] = 1.2
    monkeypatch.setattr(open_meteo.requests, "get", Mock(return_value=mocked_response(data)))

    result = open_meteo.fetch_historical_weather(39.75, 37.02, "2025-06-01", "2025-06-02")
    invalid = result[(result["date"] == pd.Timestamp("2025-06-01"))]
    invalid = invalid[invalid["variable"].isin([
        "temperature_2m_mean", "precipitation_sum", "soil_moisture_0_to_100cm_mean",
    ])]
    assert invalid["quality_status"].eq("invalid").all()
    assert invalid["value"].isna().all()


@pytest.mark.parametrize(
    ("latitude", "longitude", "start", "end"),
    [
        (91, 0, "2025-06-01", "2025-06-02"),
        (0, float("inf"), "2025-06-01", "2025-06-02"),
        (0, 0, "2025/06/01", "2025-06-02"),
        (0, 0, "2025-06-03", "2025-06-02"),
    ],
)
def test_invalid_request_inputs_raise_without_network(monkeypatch, latitude, longitude, start, end):
    request = Mock()
    monkeypatch.setattr(open_meteo.requests, "get", request)

    with pytest.raises(ValueError):
        open_meteo.fetch_historical_weather(latitude, longitude, start, end)

    request.assert_not_called()


def test_request_period_longer_than_maximum_is_rejected_without_network(monkeypatch):
    request = Mock()
    monkeypatch.setattr(open_meteo.requests, "get", request)

    with pytest.raises(ValueError, match="must not exceed"):
        open_meteo.fetch_historical_weather(39.75, 37.02, "2000-01-01", "2010-01-01")

    request.assert_not_called()


def test_http_failure_is_wrapped(monkeypatch):
    response = Mock()
    response.raise_for_status.side_effect = requests.HTTPError("503 unavailable")
    monkeypatch.setattr(open_meteo.requests, "get", Mock(return_value=response))

    with pytest.raises(open_meteo.WeatherDataError, match="request failed"):
        open_meteo.fetch_historical_weather(39.75, 37.02, "2025-06-01", "2025-06-02")


def test_timeout_is_wrapped(monkeypatch):
    request = Mock(side_effect=requests.Timeout("timed out"))
    monkeypatch.setattr(open_meteo.requests, "get", request)

    with pytest.raises(open_meteo.WeatherDataError, match="request failed") as error:
        open_meteo.fetch_historical_weather(39.75, 37.02, "2025-06-01", "2025-06-02")
    assert "timed out" not in str(error.value)


def test_provider_error_reason_is_not_exposed(monkeypatch):
    data = {"error": True, "reason": "sensitive provider diagnostic"}
    monkeypatch.setattr(open_meteo.requests, "get", Mock(return_value=mocked_response(data)))

    with pytest.raises(open_meteo.WeatherDataError, match="reported an API error") as error:
        open_meteo.fetch_historical_weather(39.75, 37.02, "2025-06-01", "2025-06-02")
    assert "sensitive provider diagnostic" not in str(error.value)


@pytest.mark.parametrize(
    "dates",
    [
        ["2025-05-31", "2025-06-01"],
        ["2025-06-01", "2025-06-01"],
    ],
)
def test_out_of_range_or_duplicate_response_dates_are_rejected(monkeypatch, dates):
    data = payload()
    data["daily"]["time"] = dates
    for variable in open_meteo.DAILY_VARIABLES:
        data["daily"][variable] = [1.0, 1.0]
    monkeypatch.setattr(open_meteo.requests, "get", Mock(return_value=mocked_response(data)))

    with pytest.raises(open_meteo.WeatherDataError, match="outside the requested range|duplicate"):
        open_meteo.fetch_historical_weather(39.75, 37.02, "2025-06-01", "2025-06-02")


def test_empty_api_response_is_rejected(monkeypatch):
    data = payload()
    data["daily"]["time"] = []
    for variable in open_meteo.DAILY_VARIABLES:
        data["daily"][variable] = []
    monkeypatch.setattr(open_meteo.requests, "get", Mock(return_value=mocked_response(data)))

    with pytest.raises(open_meteo.WeatherDataError, match="no daily observations"):
        open_meteo.fetch_historical_weather(39.75, 37.02, "2025-06-01", "2025-06-02")


def test_missing_requested_variable_is_rejected(monkeypatch):
    data = payload()
    del data["daily"]["soil_moisture_0_to_100cm_mean"]
    monkeypatch.setattr(open_meteo.requests, "get", Mock(return_value=mocked_response(data)))

    with pytest.raises(open_meteo.WeatherDataError, match="soil_moisture_0_to_100cm_mean"):
        open_meteo.fetch_historical_weather(39.75, 37.02, "2025-06-01", "2025-06-02")


def test_malformed_json_is_rejected(monkeypatch):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.side_effect = ValueError("bad json")
    monkeypatch.setattr(open_meteo.requests, "get", Mock(return_value=response))

    with pytest.raises(open_meteo.WeatherDataError, match="invalid JSON"):
        open_meteo.fetch_historical_weather(39.75, 37.02, "2025-06-01", "2025-06-02")


def test_misaligned_api_arrays_are_rejected(monkeypatch):
    data = payload()
    data["daily"]["precipitation_sum"] = [1.0]
    monkeypatch.setattr(open_meteo.requests, "get", Mock(return_value=mocked_response(data)))

    with pytest.raises(open_meteo.WeatherDataError, match="misaligned"):
        open_meteo.fetch_historical_weather(39.75, 37.02, "2025-06-01", "2025-06-02")


def test_request_limit_accepts_exact_bound_and_rejects_one_more_day():
    from datetime import date, timedelta

    start = date(2000, 1, 1)
    end = start + timedelta(days=open_meteo.MAX_REQUEST_DAYS - 1)
    validated = open_meteo._validate_request(
        0, 0, start.isoformat(), end.isoformat()
    )
    assert validated[2:] == (start, end)

    with pytest.raises(ValueError, match="must not exceed"):
        open_meteo._validate_request(
            0, 0, start.isoformat(), (end + timedelta(days=1)).isoformat()
        )