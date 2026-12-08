"""MtnPowder integration for Home Assistant."""

from __future__ import annotations

import asyncio
import contextlib
from datetime import datetime, timedelta
import json
import logging
from pathlib import Path

import aiohttp

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DEFAULT_SCAN_INTERVAL, DOMAIN, FEED_URL, ICON_JS_URL, ICON_URL
from .entity_area import cleanup_removed_mountains, get_mountain_area_names

PLATFORMS = ["sensor", "weather", "image", "geo_location", "camera"]
_PENDING_AREA_CLEANUP = "_pending_area_cleanup"

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


def _configured_mountains(entry: ConfigEntry) -> list[str]:
    """Return mountains selected in options, falling back to initial setup."""
    mountains = entry.options.get("mountains", entry.data.get("mountains", []))
    if isinstance(mountains, str):
        return [mountains]
    return list(mountains or [])


def _mountain_area_names(
    feed: dict | None, mountains: list[str]
) -> dict[str, set[str]]:
    """Build generated area names for the selected mountains."""
    return {
        mountain: get_mountain_area_names(feed or {}, mountain)
        for mountain in mountains
    }


class MtnPowderCoordinator(DataUpdateCoordinator):
    """Coordinator for MtnPowder data updates."""

    def __init__(self, hass: HomeAssistant, config_entry: ConfigEntry | None) -> None:
        """Initialize the coordinator."""
        self.session = aiohttp.ClientSession()
        self._last_etag = None
        self._last_modified = None
        self._last_data = None
        self._last_update_date = None
        self._updates_today = 0
        self._no_updates_today = 0
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
            update_method=self._async_fetch,  # type: ignore[arg-type]
            config_entry=config_entry,
        )

    async def _async_fetch(self):
        # Check date for daily reset
        current_date = datetime.now().date()
        if self._last_update_date != current_date:
            self._last_update_date = current_date
            self._updates_today = 0
            self._no_updates_today = 0
        # First, check with HEAD request if data has changed
        try:
            async with self.session.head(
                FEED_URL, timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                if resp.status != 200:
                    _LOGGER.error("HEAD request failed: %s", resp.status)
                    self._no_updates_today += 1
                    return self._with_stats(self._last_data)
                etag = resp.headers.get("ETag")
                last_modified = resp.headers.get("Last-Modified")
                if (etag and etag == self._last_etag) or (
                    last_modified and last_modified == self._last_modified
                ):
                    _LOGGER.debug("Data not changed, using cached data")
                    self._no_updates_today += 1
                    return self._with_stats(self._last_data)
        except asyncio.CancelledError:
            raise
        except aiohttp.ClientError as err:
            _LOGGER.error("Error in HEAD request: %s", err)
            self._no_updates_today += 1
            return self._with_stats(self._last_data)

        # Data has changed or first fetch, do full GET
        self._updates_today += 1
        try:
            async with self.session.get(
                FEED_URL, timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                text = await resp.text()
                # _LOGGER.debug("Response text: %s", text)
                # Update cached headers
                self._last_etag = resp.headers.get("ETag")
                _LOGGER.debug("ETAG: %s", self._last_etag)
                self._last_modified = resp.headers.get("Last-Modified")
                _LOGGER.debug("Last-Modified: %s", self._last_modified)
        except asyncio.CancelledError:
            raise
        except aiohttp.ClientError as err:
            _LOGGER.error("Error fetching feed: %s", err)
            return self._with_stats(self._last_data)

        try:
            data = json.loads(text)
        except json.JSONDecodeError as err:
            _LOGGER.error("Error parsing JSON: %s", err)
            return self._with_stats(self._last_data)

        return self._with_stats(data)

    def _with_stats(self, data):
        """Return and cache feed data with current update statistics."""
        if data is None:
            return None

        stats = {
            "updates_today": self._updates_today,
            "no_updates_today": self._no_updates_today,
        }
        self._last_data = {
            **data,
            "Resorts": [
                {**resort, "stats": stats} for resort in data.get("Resorts", [])
            ],
        }
        return self._last_data


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the MtnPowder integration."""
    hass.data.setdefault(DOMAIN, {})
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                ICON_URL,
                str(Path(__file__).parent / "icons"),
                cache_headers=False,
            )
        ]
    )
    add_extra_js_url(hass, ICON_JS_URL)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up MtnPowder from a config entry."""
    hass.data.setdefault(DOMAIN, {})

    # create coordinator per config entry and store by entry_id
    coordinator = MtnPowderCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    hass.data[DOMAIN].setdefault(_PENDING_AREA_CLEANUP, {}).pop(entry.entry_id, None)
    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator,
        "title": entry.title,
        "mountains": _configured_mountains(entry),
    }

    entry.async_on_unload(entry.add_update_listener(async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload after options change and clean up areas for removed mountains."""
    entry_data = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
    old_mountains = set(entry_data.get("mountains", []))
    new_mountains = set(_configured_mountains(entry))
    removed_mountains = old_mountains - new_mountains
    if old_mountains == new_mountains:
        return

    coordinator = entry_data.get("coordinator")
    feed = coordinator.data if coordinator else None
    mountain_area_names = _mountain_area_names(feed, list(removed_mountains))

    if await hass.config_entries.async_reload(entry.entry_id) and removed_mountains:
        cleanup_removed_mountains(hass, entry.entry_id, mountain_area_names)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove areas associated with the integration's selected mountains."""
    domain_data = hass.data.get(DOMAIN, {})
    entry_data = domain_data.get(entry.entry_id)
    pending_area_cleanup = domain_data.get(_PENDING_AREA_CLEANUP, {})
    mountain_area_names = pending_area_cleanup.pop(entry.entry_id, None)

    if entry_data:
        coordinator = entry_data.get("coordinator")
        mountain_area_names = _mountain_area_names(
            coordinator.data if coordinator else None,
            entry_data.get("mountains", _configured_mountains(entry)),
        )
    elif mountain_area_names is None:
        mountain_area_names = {
            mountain: set() for mountain in _configured_mountains(entry)
        }

    if mountain_area_names:
        cleanup_removed_mountains(
            hass,
            entry.entry_id,
            mountain_area_names,
            removing_config_entry=True,
        )


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        domain_data = hass.data.get(DOMAIN, {})
        entry_data = domain_data.get(entry.entry_id)
        if entry_data:
            coordinator = entry_data.get("coordinator")
            domain_data.setdefault(_PENDING_AREA_CLEANUP, {})[entry.entry_id] = (
                _mountain_area_names(
                    coordinator.data if coordinator else None,
                    entry_data.get("mountains", []),
                )
            )
            domain_data.pop(entry.entry_id)
            with contextlib.suppress(Exception):
                await coordinator.session.close()
    return unload_ok
