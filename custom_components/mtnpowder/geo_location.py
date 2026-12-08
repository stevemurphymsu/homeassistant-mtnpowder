"""Geolocation platform for MtnPowder feed."""

from __future__ import annotations

import logging
import math

from homeassistant.components.geo_location import GeolocationEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


def _coordinate(
    value: str | int | float | None, minimum: float, maximum: float
) -> float | None:
    """Parse and validate a geographic coordinate."""
    if value is None or isinstance(value, bool) or value == "--":
        return None
    try:
        coordinate = float(value)
    except TypeError, ValueError:
        return None
    if not math.isfinite(coordinate) or not minimum <= coordinate <= maximum:
        return None
    return coordinate


def _parking_locations(resort: dict) -> list[tuple[str, str, float, float]]:
    """Return parking lots that have a valid latitude and longitude."""
    locations = []
    for index, lot in enumerate(resort.get("ParkingLots", [])):
        if not isinstance(lot, dict):
            continue
        latitude = _coordinate(lot.get("Lat"), -90, 90)
        longitude = _coordinate(lot.get("Lng"), -180, 180)
        if latitude is None or longitude is None:
            continue
        name = str(lot.get("Name") or f"Parking Lot {index + 1}")
        location_id = str(lot.get("SanityID") or f"{name}_{index}")
        locations.append((location_id, name, latitude, longitude))
    return locations


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    """Set up geolocation entities for parking lots with coordinates."""
    entry_data = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if not entry_data:
        _LOGGER.error("MtnPowder entry data not found for %s", entry.entry_id)
        return

    coordinator = entry_data.get("coordinator")
    feed = coordinator.data if coordinator else None
    if not feed:
        return

    entities = []
    for mountain in entry_data.get("mountains", entry.data.get("mountains", [])):
        resort = next(
            (item for item in feed.get("Resorts", []) if item.get("Name") == mountain),
            None,
        )
        if resort is None:
            continue
        entities.extend(
            MtnPowderParkingLocation(mountain, location_id, name, latitude, longitude)
            for location_id, name, latitude, longitude in _parking_locations(resort)
        )

    async_add_entities(entities)


class MtnPowderParkingLocation(GeolocationEvent):
    """A geolocation event for a resort parking lot."""

    _attr_should_poll = False
    _attr_source = DOMAIN
    _attr_icon = "mdi:parking"

    def __init__(
        self,
        mountain: str,
        location_id: str,
        name: str,
        latitude: float,
        longitude: float,
    ) -> None:
        """Initialize the parking location."""
        self._attr_name = f"{mountain} {name}"
        self._attr_unique_id = f"{mountain}_parking_{location_id}"
        self._attr_latitude = latitude
        self._attr_longitude = longitude
