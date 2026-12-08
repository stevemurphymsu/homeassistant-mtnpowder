"""Image platform for MtnPowder feed."""

from __future__ import annotations

import logging
from urllib.parse import urlsplit

from homeassistant.components.image import ImageEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

_IMAGE_EXTENSIONS = (
    ".avif",
    ".bmp",
    ".gif",
    ".jpeg",
    ".jpg",
    ".png",
    ".svg",
    ".tif",
    ".tiff",
    ".webp",
)


def _is_http_url(url: object) -> bool:
    """Return whether a value is an absolute HTTP(S) URL."""
    if not isinstance(url, str):
        return False
    try:
        parsed_url = urlsplit(url)
    except ValueError:
        return False
    return parsed_url.scheme in {"http", "https"} and bool(parsed_url.netloc)


def _is_image_url(url: object) -> bool:
    """Return whether a URL has a known image-file extension."""
    if not isinstance(url, str) or not _is_http_url(url):
        return False
    return urlsplit(url).path.casefold().endswith(_IMAGE_EXTENSIONS)


def _image_sources(resort: dict) -> list[tuple[str, str, str]]:
    """Return direct image URLs included in a resort's feed data."""
    sources: list[tuple[str, str, str]] = []
    seen_urls: set[str] = set()

    def add_source(key: str, name: str, url: object) -> None:
        if not isinstance(url, str) or not _is_http_url(url) or url in seen_urls:
            return
        seen_urls.add(url)
        sources.append((key, name, url))

    layout_options = resort.get("LayoutOptions", {})
    maps = layout_options.get("Maps", []) if isinstance(layout_options, dict) else []
    if isinstance(maps, list):
        for index, map_data in enumerate(maps):
            if not isinstance(map_data, dict):
                continue
            title = map_data.get("Title") or f"Map {index + 1}"
            thumbnail_url = map_data.get("ThumbnailUrl")
            add_source(
                f"map_{index}_thumbnail",
                f"{title} Thumbnail",
                thumbnail_url,
            )
            map_url = map_data.get("MapUrl")
            if str(map_data.get("MapType", "")).casefold() == "image" and _is_image_url(
                map_url
            ):
                add_source(f"map_{index}", title, map_url)

    parking_map_url = resort.get("ParkingAreasMapUrl")
    if _is_image_url(parking_map_url):
        add_source("parking_areas_map", "Parking Areas Map", parking_map_url)

    return sources


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    """Set up image entities from the selected resorts' feed data."""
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
            MtnPowderImage(hass, mountain, key, name, url)
            for key, name, url in _image_sources(resort)
        )

    async_add_entities(entities)


class MtnPowderImage(ImageEntity):
    """A remote image included in the MtnPowder feed."""

    _attr_should_poll = False

    def __init__(
        self, hass: HomeAssistant, mountain: str, key: str, name: str, url: str
    ) -> None:
        """Initialize the image entity."""
        super().__init__(hass)
        self._attr_name = f"{mountain} {name}"
        self._attr_unique_id = f"{mountain}_{key}"
        self._attr_image_url = url
