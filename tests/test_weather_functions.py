"""Test MtnPowder weather utility functions."""

import asyncio
from unittest.mock import Mock

from homeassistant.components.weather.const import WeatherEntityFeature
import pytest

from custom_components.mtnpowder.weather import (
    MtnPowderWeather,
    _direction_to_bearing,
    _map_condition,
)


def test_direction_to_bearing():
    """Test wind direction to bearing conversion."""
    assert _direction_to_bearing("N") == 0
    assert _direction_to_bearing("E") == 90
    assert _direction_to_bearing("S") == 180
    assert _direction_to_bearing("W") == 270
    assert _direction_to_bearing("NE") == 45
    assert _direction_to_bearing("SW") == 225
    assert _direction_to_bearing("invalid") is None


def test_map_condition():
    """Test weather condition mapping."""
    assert _map_condition("Clear") == "sunny"
    assert _map_condition("Cloudy") == "cloudy"
    assert _map_condition("Rainy") == "rainy"
    assert _map_condition("Snowy") == "snowy"
    assert _map_condition("partly_cloudy") == "partlycloudy"
    assert _map_condition("rain_snow") == "snowy-rainy"
    assert _map_condition("Unknown") is None


def test_daily_forecast_uses_feed_schema(sample_feed):
    """Test that feed forecast data is exposed using Home Assistant's daily API."""
    resort = sample_feed["Resorts"][0]
    resort["Forecast"]["OneDay"].update(
        {
            "conditions": "rain_snow",
            "temp_high_c": "-7",
            "temp_low_c": "-12",
            "forecasted_snow_day_in": "1-2",
            "forecasted_snow_night_in": "0-1",
        }
    )
    resort["Forecast"]["OneDay"]["avewind"].update({"dir": "W", "kph": "10"})
    entity = MtnPowderWeather(Mock(data=sample_feed), "Stratton", "Base")

    forecast = asyncio.run(entity.async_forecast_daily())

    assert entity.supported_features & WeatherEntityFeature.FORECAST_DAILY
    assert len(forecast) == 5
    assert forecast[0]["datetime"] == "2025-11-25T12:00:00+00:00"
    assert forecast[0]["condition"] == "snowy-rainy"
    assert forecast[0]["native_temperature"] == -7.0
    assert forecast[0]["native_templow"] == -12.0
    assert forecast[0]["native_precipitation"] == 25.4
    assert forecast[0]["day_comments"] == "Sample text"
    assert forecast[0]["night_comments"] == "Sample text"
    assert forecast[0]["feed_data"]["forecasted_snow_day_in"] == "1-2"
    assert forecast[0]["native_wind_speed"] == 10
    assert forecast[0]["wind_bearing"] == 270


def test_daily_forecast_includes_wind_and_snow_for_all_five_days(sample_feed):
    """Test every daily forecast includes wind direction and available snowfall."""
    resort = sample_feed["Resorts"][0]
    day_keys = ("OneDay", "TwoDay", "ThreeDay", "FourDay", "FiveDay")
    directions = ("N", "NE", "E", "S", "W")
    bearings = (0, 45, 90, 180, 270)

    for index, day_key in enumerate(day_keys):
        day_data = resort["Forecast"][day_key]
        day_data["avewind"].update(
            {"dir": directions[index], "kph": str((index + 1) * 5)}
        )
        day_data.update(
            {
                "forecasted_snow_day_in": str(index + 1),
                "forecasted_snow_night_in": str(index + 2),
                "forecasted_snow_in": str((index + 1) * 2 + 1),
                "forecasted_snow_cm": str((index + 1) * 2.54),
            }
        )

    forecast = asyncio.run(
        MtnPowderWeather(
            Mock(data=sample_feed), "Stratton", "Base"
        ).async_forecast_daily()
    )

    assert len(forecast) == 5
    for index, day_forecast in enumerate(forecast):
        assert day_forecast["native_wind_speed"] == (index + 1) * 5
        assert day_forecast["wind_direction"] == directions[index]
        assert day_forecast["wind_bearing"] == bearings[index]
        assert day_forecast["native_precipitation"] == pytest.approx(
            ((index + 1) + (index + 2)) * 25.4
        )
        assert day_forecast["forecasted_snow_in"] == str((index + 1) * 2 + 1)

    resort["Forecast"]["FiveDay"].update(
        {
            "forecasted_snow_day_in": "--",
            "forecasted_snow_night_in": "--",
            "forecasted_snow_day_cm": "--",
            "forecasted_snow_night_cm": "--",
            "forecasted_snow_in": "5",
        }
    )
    resort["Forecast"]["TwoDay"].update(
        {
            "forecasted_snow_day_in": "--",
            "forecasted_snow_night_in": "--",
            "forecasted_snow_day_cm": "1",
            "forecasted_snow_night_cm": "2",
        }
    )
    fallback_forecast = asyncio.run(
        MtnPowderWeather(
            Mock(data=sample_feed), "Stratton", "Base"
        ).async_forecast_daily()
    )
    assert fallback_forecast[1]["native_precipitation"] == pytest.approx(30)
    assert fallback_forecast[4]["native_precipitation"] == pytest.approx(127)


def test_current_weather_exposes_feed_values_including_zeroes(sample_feed):
    """Test normalized current weather and raw feed data are exposed."""
    area_data = sample_feed["Resorts"][0]["CurrentConditions"]["Base"]
    area_data.update(
        {
            "DewPointC": "0",
            "Humidity": 0,
            "UvIndex": "0",
            "WindChillC": "0",
            "WindGustsKph": 0,
            "WindStrengthKph": 0,
        }
    )
    entity = MtnPowderWeather(Mock(data=sample_feed), "Stratton", "Base")
    entity.async_write_ha_state = Mock()

    assert entity.native_dew_point == 0
    assert entity.native_apparent_temperature == 0
    assert entity.native_wind_gust_speed == 0
    assert entity.uv_index == 0
    assert entity.native_wind_speed == 0
    assert entity.humidity == 0

    entity._handle_coordinator_update()
    assert entity._attr_extra_state_attributes["TemperatureF"] == "41"
    assert entity._attr_extra_state_attributes["forecast_day_comments"] == "Sample text"
    assert (
        entity._attr_extra_state_attributes["feed_forecast"]["NightComments"]
        == "Sample text"
    )
