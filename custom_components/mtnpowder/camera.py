"""Camera platform for YouTube feeds in MtnPowder."""

from __future__ import annotations

import logging
import re
from urllib.parse import parse_qs, urlsplit

import aiohttp

from homeassistant.components.camera import Camera
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .entity_area import assign_entity_to_area

_LOGGER = logging.getLogger(__name__)

_LABEL_KEYS = ("CameraName", "WebcamName", "Title", "Name", "Label")
_CAMERA_WORDS = {"cam", "camera", "cameras", "webcam", "webcams"}
_DEFAULT_YOUTUBE_CAMERAS = {
    "Stratton": (
        (
            "H-_sGi4Sbtk",
            "Base Cam at Stratton Mountain Resort",
            "https://www.youtube.com/watch?v=H-_sGi4Sbtk",
        ),
    )
}


def _youtube_video_id(url: str) -> str | None:
    """Extract a YouTube video ID from a single-video URL."""
    try:
        parsed_url = urlsplit(url)
    except ValueError:
        return None
    if parsed_url.scheme not in {"http", "https"}:
        return None

    host = (parsed_url.hostname or "").casefold()
    path_parts = parsed_url.path.strip("/").split("/")
    if host in {"youtu.be", "www.youtu.be"}:
        video_id = path_parts[0] if path_parts else ""
    elif host in {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "youtube-nocookie.com",
        "www.youtube-nocookie.com",
    }:
        if parsed_url.path.rstrip("/") == "/watch":
            video_id = parse_qs(parsed_url.query).get("v", [""])[0]
        elif len(path_parts) == 2 and path_parts[0] in {
            "embed",
            "live",
            "shorts",
            "v",
        }:
            video_id = path_parts[1]
        else:
            return None
    else:
        return None

    return video_id if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id) else None


def _word_tokens(value: str) -> list[str]:
    """Split names into case-insensitive words, including camel-case names."""
    value = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", value)
    return re.findall(r"[^\W_]+", value.casefold())


def _mountain_area_names(resort: dict) -> list[str]:
    """Return unique source area names for a resort."""
    names = []
    for area in resort.get("MountainAreas", []):
        if isinstance(area, dict) and isinstance(area.get("Name"), str):
            names.append(area["Name"])
    conditions = resort.get("CurrentConditions", {})
    if isinstance(conditions, dict):
        names.extend(name for name in conditions if isinstance(name, str))
    return list(dict.fromkeys(names))


def _matching_area(camera_name: str, area_names: list[str]) -> str | None:
    """Match a camera name to the most specific named mountain area."""
    camera_words = _word_tokens(camera_name)
    matches = []
    for area_name in area_names:
        area_words = _word_tokens(area_name)
        if not area_words:
            continue
        if any(
            camera_words[index : index + len(area_words)] == area_words
            for index in range(len(camera_words) - len(area_words) + 1)
        ):
            matches.append(area_name)
    return max(
        matches, key=lambda name: (len(_word_tokens(name)), len(name)), default=None
    )


def _youtube_sources(resort: dict) -> list[tuple[str, str, str]]:
    """Find named YouTube video links that represent camera feeds."""
    area_names = _mountain_area_names(resort)
    sources = []
    seen_video_ids = set()

    def visit(value: object, path: tuple[str, ...], inherited_name: str | None) -> None:
        if isinstance(value, dict):
            name = next(
                (
                    value[key].strip()
                    for key in _LABEL_KEYS
                    if isinstance(value.get(key), str) and value[key].strip()
                ),
                inherited_name,
            )
            for key, child in value.items():
                child_path = (*path, str(key))
                if isinstance(child, str) and (video_id := _youtube_video_id(child)):
                    label = name or f"YouTube camera {video_id}"
                    path_words = _word_tokens(" ".join(child_path))
                    is_camera = (
                        any(word in _CAMERA_WORDS for word in _word_tokens(label))
                        or any(word in _CAMERA_WORDS for word in path_words)
                        or _matching_area(label, area_names) is not None
                    )
                    if is_camera and video_id not in seen_video_ids:
                        sources.append((video_id, label, child))
                        seen_video_ids.add(video_id)
                visit(child, child_path, name)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                visit(child, (*path, str(index)), inherited_name)

    visit(resort, (), None)
    return sources


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    """Set up YouTube thumbnail cameras for selected resorts."""
    entry_data = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if not entry_data:
        _LOGGER.error("MtnPowder entry data not found for %s", entry.entry_id)
        return

    coordinator = entry_data.get("coordinator")
    feed = coordinator.data if coordinator else None
    if not feed:
        return

    entities = []
    mountains = entry_data.get("mountains", entry.data.get("mountains", []))
    for mountain in mountains:
        resort = next(
            (item for item in feed.get("Resorts", []) if item.get("Name") == mountain),
            None,
        )
        if resort is None:
            continue

        cameras = {
            video_id: (name, f"https://www.youtube.com/watch?v={video_id}")
            for video_id, name, _ in _DEFAULT_YOUTUBE_CAMERAS.get(mountain, ())
        }
        for video_id, name, url in _youtube_sources(resort):
            cameras.setdefault(video_id, (name, url))

        area_names = _mountain_area_names(resort)
        entities.extend(
            MtnPowderYoutubeCamera(
                mountain,
                video_id,
                name,
                url,
                _matching_area(name, area_names),
                coordinator.session,
            )
            for video_id, (name, url) in cameras.items()
        )

    async_add_entities(entities)


class MtnPowderYoutubeCamera(Camera):
    """A still-image camera backed by a YouTube video thumbnail."""

    _attr_brand = "YouTube"

    def __init__(
        self,
        mountain: str,
        video_id: str,
        name: str,
        youtube_url: str,
        area: str | None,
        session: aiohttp.ClientSession,
    ) -> None:
        """Initialize the YouTube thumbnail camera."""
        super().__init__()
        self._mountain = mountain
        self._session = session
        self._attr_name = f"{mountain} {name}"
        self._attr_unique_id = f"{mountain}_{video_id}"
        self._attr_extra_state_attributes = {"youtube_url": youtube_url}
        self._thumbnail_url = f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
        self._area = area
        self.content_type = "image/jpeg"

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        """Fetch the current YouTube thumbnail for the camera image."""
        _ = (width, height)
        try:
            async with self._session.get(
                self._thumbnail_url,
                timeout=aiohttp.ClientTimeout(total=15),
            ) as response:
                response.raise_for_status()
                content_type = response.headers.get("content-type", "").split(
                    ";", maxsplit=1
                )[0]
                if content_type and not content_type.casefold().startswith("image/"):
                    _LOGGER.error(
                        "%s: YouTube thumbnail returned non-image content type %s",
                        self.name,
                        content_type,
                    )
                    return None
                self.content_type = content_type or "image/jpeg"
                return await response.read()
        except TimeoutError as err:
            _LOGGER.error("%s: Timed out getting YouTube thumbnail: %s", self.name, err)
            return None
        except aiohttp.ClientError as err:
            _LOGGER.error("%s: Error getting YouTube thumbnail: %s", self.name, err)
            return None

    async def async_added_to_hass(self) -> None:
        """Assign the camera to its matching mountain area."""
        await super().async_added_to_hass()
        if self.entity_id is not None and self._area is not None:
            assign_entity_to_area(self.hass, self.entity_id, self._mountain, self._area)
