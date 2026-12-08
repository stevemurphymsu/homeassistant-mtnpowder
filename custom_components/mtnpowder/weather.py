"""Weather platform for MtnPowder."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from homeassistant.components.weather import WeatherEntity
from homeassistant.components.weather.const import WeatherEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    UnitOfLength,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
)

from .const import DOMAIN
from .entity_area import assign_entity_to_area

_LOGGER = logging.getLogger(__name__)


def _direction_to_bearing(direction: str) -> int | None:
    """Convert wind direction string to bearing in degrees."""
    directions = {
        "N": 0,
        "NNE": 22,
        "NE": 45,
        "ENE": 67,
        "E": 90,
        "ESE": 112,
        "SE": 135,
        "SSE": 157,
        "S": 180,
        "SSW": 202,
        "SW": 225,
        "WSW": 247,
        "W": 270,
        "WNW": 292,
        "NW": 315,
        "NNW": 337,
    }
    return directions.get(direction.upper())


def _map_condition(condition: str) -> str | None:
    """Map API condition to HA condition."""
    mapping = {
        "clear": "sunny",
        "mostly clear": "sunny",
        "mostly sunny": "sunny",
        "sunny": "sunny",
        "cloudy": "cloudy",
        "fog": "fog",
        "hail": "hail",
        "lightning": "lightning",
        "lightning rain": "lightning-rainy",
        "rain": "rainy",
        "rainy": "rainy",
        "rain snow": "snowy-rainy",
        "snow and rain": "snowy-rainy",
        "snow": "snowy",
        "snowy": "snowy",
        "snow showers": "snowy",
        "snow wind": "snowy",
        "windy": "windy",
        "mostly cloudy": "partlycloudy",
        "partly cloudy": "partlycloudy",
    }
    return mapping.get(condition.lower().replace("_", " ").strip())


def _snow_to_millimeters(
    amount: str | int | float | None, millimeters_per_unit: float = 25.4
) -> float | None:
    """Convert a feed snow amount to millimeters."""
    if amount is None or amount == "--":
        return None
    try:
        snow_amount = float(str(amount).split("-", maxsplit=1)[0])
    except ValueError:
        return None
    return snow_amount * millimeters_per_unit


def _number_from_feed(value: Any) -> float | None:
    """Parse a numeric feed value, treating the feed's empty marker as unavailable."""
    if value is None or value == "--":
        return None
    try:
        return float(value)
    except TypeError, ValueError:
        return None


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
):
    """Set up the weather from a config entry."""

    entry_data = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if not entry_data:
        _LOGGER.error("MtnPowder entry data not found for %s", entry.entry_id)
        return

    coordinator = entry_data.get("coordinator")
    mountains = entry_data.get("mountains", entry.data.get("mountains"))

    if mountains:
        weather_entities = []
        for mountain in mountains:
            # Areas: Base, MidMountain, Summit
            resort = next(
                item for item in coordinator.data["Resorts"] if item["Name"] == mountain
            )
            areas = resort.get("CurrentConditions", [])
            for area in areas:
                weather_entities.append(MtnPowderWeather(coordinator, mountain, area))
        async_add_entities(weather_entities, True)


class MtnPowderWeather(CoordinatorEntity, WeatherEntity):
    """Weather entity for MtnPowder areas."""

    _attr_supported_features = WeatherEntityFeature.FORECAST_DAILY
    _attr_native_precipitation_unit = UnitOfLength.MILLIMETERS

    def __init__(
        self, coordinator: DataUpdateCoordinator, mountain: str, area: str
    ) -> None:
        """Initialize the weather entity."""
        super().__init__(coordinator)
        self._mountain = mountain
        self._area = area
        self._attr_name = "Weather"
        self.unique_id = f"{mountain}_{area}_weather"
        self._attr_extra_state_attributes = {}

    @property
    def available(self):
        """Return if the entity is available."""
        return self.coordinator.data is not None

    def _current_area_data(self) -> dict[str, Any]:
        """Return this entity's current weather data from the coordinator."""
        if not self.coordinator.data:
            return {}
        resort = next(
            (
                item
                for item in self.coordinator.data.get("Resorts", [])
                if item.get("Name") == self._mountain
            ),
            None,
        )
        if resort is None:
            return {}
        return resort.get("CurrentConditions", {}).get(self._area, {})

    @property
    def native_temperature(self):
        """Return the temperature."""
        return _number_from_feed(self._current_area_data().get("TemperatureC"))

    @property
    def native_temperature_unit(self):
        """Return the unit of measurement."""
        return UnitOfTemperature.CELSIUS

    @property
    def humidity(self):
        """Return the humidity."""
        return _number_from_feed(self._current_area_data().get("Humidity"))

    @property
    def native_wind_speed(self):
        """Return the wind speed."""
        return _number_from_feed(self._current_area_data().get("WindStrengthKph"))

    @property
    def native_wind_speed_unit(self):
        """Return the wind speed unit."""
        return UnitOfSpeed.KILOMETERS_PER_HOUR

    @property
    def wind_bearing(self):
        """Return the wind bearing."""
        direction = self._current_area_data().get("WindDirection")
        return _direction_to_bearing(direction) if direction else None

    @property
    def native_pressure(self):
        """Return the pressure."""
        return _number_from_feed(self._current_area_data().get("PressureMB"))

    @property
    def native_pressure_unit(self):
        """Return the pressure unit."""
        return UnitOfPressure.MBAR

    @property
    def native_dew_point(self):
        """Return the dew point temperature."""
        return _number_from_feed(self._current_area_data().get("DewPointC"))

    @property
    def native_apparent_temperature(self):
        """Return the feed's wind chill as the apparent temperature."""
        return _number_from_feed(self._current_area_data().get("WindChillC"))

    @property
    def native_wind_gust_speed(self):
        """Return the wind gust speed."""
        return _number_from_feed(self._current_area_data().get("WindGustsKph"))

    @property
    def uv_index(self):
        """Return the UV index."""
        return _number_from_feed(self._current_area_data().get("UvIndex"))

    @property
    def condition(self):
        """Return the weather condition."""
        api_condition = self._current_area_data().get("Skies")
        return _map_condition(api_condition) if api_condition else None

    async def async_forecast_daily(self) -> list[dict[str, Any]] | None:
        """Return the forecast."""
        resort = next(
            item
            for item in self.coordinator.data["Resorts"]
            if item["Name"] == self._mountain
        )
        if not resort:
            return None
        forecast_data = resort.get("Forecast", {})
        if not forecast_data:
            return None
        forecasts = []
        day_keys = ["OneDay", "TwoDay", "ThreeDay", "FourDay", "FiveDay"]
        for day_key in day_keys:
            day_data = forecast_data.get(day_key)
            if not day_data:
                continue
            date_str = day_data.get("date")
            if not date_str:
                continue
            try:
                forecast_datetime = datetime.fromisoformat(
                    f"{date_str}T12:00:00+00:00"
                ).isoformat()
            except ValueError:
                continue
            condition = _map_condition(day_data.get("conditions", ""))
            try:
                temperature = float(
                    day_data.get("temp_high_c", day_data.get("temp_high_f"))
                )
                temperature_low = float(
                    day_data.get("temp_low_c", day_data.get("temp_low_f"))
                )
                if day_data.get("temp_high_c") is None:
                    temperature = (temperature - 32) * 5 / 9
                if day_data.get("temp_low_c") is None:
                    temperature_low = (temperature_low - 32) * 5 / 9
            except KeyError, TypeError, ValueError:
                continue

            forecast = {
                "datetime": forecast_datetime,
                "condition": condition,
                "native_temperature": temperature,
                "native_templow": temperature_low,
                "feed_data": day_data,
            }
            wind_data = day_data.get("avewind")
            if isinstance(wind_data, dict):
                wind_speed = _number_from_feed(wind_data.get("kph"))
                if wind_speed is not None:
                    forecast["native_wind_speed"] = wind_speed
                wind_direction = wind_data.get("dir")
                if isinstance(wind_direction, str) and wind_direction != "--":
                    forecast["wind_direction"] = wind_direction
                    if (bearing := _direction_to_bearing(wind_direction)) is not None:
                        forecast["wind_bearing"] = bearing
            if day_key == "OneDay":
                if day_comments := forecast_data.get("DayComments"):
                    forecast["day_comments"] = day_comments
                if night_comments := forecast_data.get("NightComments"):
                    forecast["night_comments"] = night_comments
            for snow_key in (
                "forecasted_snow_in",
                "forecasted_snow_cm",
                "forecasted_snow_day_in",
                "forecasted_snow_day_cm",
                "forecasted_snow_night_in",
                "forecasted_snow_night_cm",
            ):
                if snow_key in day_data:
                    forecast[snow_key] = day_data[snow_key]
            snow_day = _snow_to_millimeters(day_data.get("forecasted_snow_day_in"))
            if snow_day is None:
                snow_day = _snow_to_millimeters(
                    day_data.get("forecasted_snow_day_cm"), 10
                )
            snow_night = _snow_to_millimeters(day_data.get("forecasted_snow_night_in"))
            if snow_night is None:
                snow_night = _snow_to_millimeters(
                    day_data.get("forecasted_snow_night_cm"), 10
                )
            if snow_day is not None or snow_night is not None:
                forecast["native_precipitation"] = round(
                    (snow_day or 0) + (snow_night or 0), 2
                )
            else:
                total_snow = _snow_to_millimeters(day_data.get("forecasted_snow_in"))
                if total_snow is None:
                    total_snow = _snow_to_millimeters(
                        day_data.get("forecasted_snow_cm"), 10
                    )
                if total_snow is not None:
                    forecast["native_precipitation"] = round(total_snow, 2)
            forecasts.append(forecast)
        return forecasts

    async def async_added_to_hass(self):
        """Handle entity being added to hass."""
        await super().async_added_to_hass()
        if self.entity_id is not None:
            assign_entity_to_area(
                self.hass,
                self.entity_id,
                self._mountain,
                self._area,
            )
        if not self.coordinator.data:
            return
        self._handle_coordinator_update()

    def _handle_coordinator_update(self) -> None:
        """Handle coordinator update."""
        area_data = self._current_area_data()
        resort = next(
            (
                item
                for item in self.coordinator.data.get("Resorts", [])
                if item.get("Name") == self._mountain
            ),
            None,
        )
        forecast_data = resort.get("Forecast", {}) if resort else {}
        self._attr_extra_state_attributes = {
            **area_data,
            "feed_forecast": forecast_data,
            "forecast_day_comments": forecast_data.get("DayComments"),
            "forecast_night_comments": forecast_data.get("NightComments"),
        }
        self.async_write_ha_state()
