"""Sensor platform for MtnPowder feed."""

from __future__ import annotations

import logging
import re
import unicodedata
from html.parser import HTMLParser

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
)
from .const import DOMAIN
from .entity_area import assign_entity_to_area

_LOGGER = logging.getLogger(__name__)

_SNOW_REPORT_COUNT_KEYS = {
    "TotalOpenTrails",
    "TotalTrails",
    "TotalTrailsMakingSnow",
    "GroomedTrails",
    "TotalOpenLifts",
    "TotalLifts",
    "TotalOpenActivities",
    "TotalActivities",
    "TotalOpenParks",
    "TotalParks",
    "OpenNightParks",
    "TotalNightParks",
    "TotalParkFeatures",
    "OpenNightTrails",
    "TotalNightTrails",
}

_ACTIVITY_ICON_KEYWORDS = (
    ("gondola", ("gondola", "tram", "cable car")),
    (
        "chairlift",
        ("chairlift", "scenic lift", "sky chair", "daly lift", "quicksilver"),
    ),
    ("tubing", ("tubing", "tube park", "snow play")),
    ("snowmobile", ("snowmobile", "snowcat", "offroad", "off-road", "utv")),
    ("cycling", ("bike", "biking", "cycling")),
    (
        "food",
        (
            "cafe",
            "restaurant",
            "grill",
            "dining",
            "bar",
            "food",
            "deli",
            "coffee",
            "lunch",
            "market",
            "brew",
            "kitchen",
            "apres",
            "benedicts",
            "cast and cut",
            "rifugio",
            "signatures",
            "green apron",
            "corduroy",
            "sticky wicket",
            "bear's den",
            "tommy's",
            "grizzly's",
            "brass tag",
            "summit house",
            "legends cafe",
        ),
    ),
    ("snowshoe", ("snowshoeing", "snowshoe tours")),
    (
        "skiing",
        (
            "ski",
            "snowboard",
            "uphill travel",
            "uphill access",
            "terrain park",
            "first tracks",
            "nordic",
            "cross-country",
            "nastar",
            "alpine touring",
        ),
    ),
    (
        "golf",
        ("golf", "putting", "driving range", "front nine", "back nine", "little shot"),
    ),
    (
        "water",
        (
            "water",
            "swim",
            "beach",
            "kayak",
            "paddle",
            "pool",
            "aquatic",
            "nautique",
            "lake activities",
            "parc plage",
        ),
    ),
    ("skating", ("skating", "skate", "ice gardens")),
    ("tennis", ("tennis", "pickleball")),
    (
        "climbing",
        (
            "climb",
            "rope course",
            "high ropes",
            "via ferrata",
            "skywalk challenge",
            "adventure course",
        ),
    ),
    (
        "zipline",
        ("zipline", "ziptrek", "zip line", "canopy", "triple zips"),
    ),
    (
        "coaster",
        (
            "coaster",
            "luge",
            "bobsled",
            "alpine slide",
            "ball run",
            "chute",
            "sluice box",
        ),
    ),
    ("trampoline", ("trampoline", "bungee", "bungy", "jump zone")),
    ("fitness", ("fitness", "yoga", "training center", "workout", "gym", "spa")),
    ("horse", ("horseback",)),
    ("fishing", ("fishing",)),
    ("archery", ("archery", "sporting clay")),
    (
        "arcade",
        ("arcade", "virtual reality", "mission laser", "mission liberte"),
    ),
    (
        "kids",
        (
            "children",
            "kids",
            "playscape",
            "univers toutou",
            "discovery meadow",
            "nextgen",
        ),
    ),
    (
        "shop",
        (
            "shop",
            "store",
            "rental",
            "demo center",
            "tune",
            "mercantile",
            "test center",
            "locker room",
            "helly hansen",
        ),
    ),
    (
        "ticket",
        ("ticket", "pass office", "sales location", "skier services", "contact center"),
    ),
    ("shuttle", ("shuttle", "bus")),
    ("lodging", ("lodge", "chalet", "cabin", "hut", "yurt")),
    (
        "viewpoint",
        ("observation tower", "scenic", "panoramic", "evergreen peak"),
    ),
    (
        "mountain",
        (
            "trail",
            "ridge",
            "peak",
            "canyon",
            "loop",
            "vista",
            "backcountry",
            "mountain top",
            "southback",
            "arwines",
            "highway to heaven",
            "mile loop",
            "hiking",
            "moonbeam area",
        ),
    ),
    (
        "museum",
        (
            "museum",
            "display",
            "fossil",
            "mining",
            "interpretive",
            "geocach",
            "olympic",
            "birds of prey",
            "washoe",
            "tonga lumina",
            "nature",
            "path of light",
        ),
    ),
    ("event", ("festival", "series", "event", "path of light")),
    ("art", ("studio", "creatif", "creative")),
    (
        "tour",
        (
            "tour",
            "guide",
            "experience",
            "walk",
            "discovery",
            "adventure dining",
            "all seasons",
            "camp",
        ),
    ),
    ("adventure", ("adventure", "activity centre", "activity center", "ball & track")),
)


def _activity_icon_type(activity_name: str) -> str:
    """Choose a custom icon category from a feed activity's display name."""
    normalized_name = "".join(
        character
        for character in unicodedata.normalize("NFKD", activity_name).casefold()
        if not unicodedata.combining(character)
    ).replace("\u2019", "'")
    if normalized_name.strip() == "snowshoe":
        return "snowshoe"
    for icon_type, keywords in _ACTIVITY_ICON_KEYWORDS:
        if any(keyword in normalized_name for keyword in keywords):
            return icon_type
    if normalized_name.strip() == "course":
        return "adventure"
    return "general"


class _EntityValueHTMLParser(HTMLParser):
    """Extract readable text from HTML entity values."""

    _SEPARATOR_TAGS = {
        "article",
        "blockquote",
        "br",
        "div",
        "footer",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "header",
        "hr",
        "li",
        "ol",
        "p",
        "section",
        "table",
        "td",
        "th",
        "tr",
        "ul",
    }

    def __init__(self) -> None:
        """Initialize the text collector."""
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._ignore_content = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Separate block elements and ignore script/style content."""
        if tag in {"script", "style"}:
            self._ignore_content = True
        elif not self._ignore_content and tag in self._SEPARATOR_TAGS:
            self._parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        """Stop ignoring script/style content and separate block elements."""
        if tag in {"script", "style"}:
            self._ignore_content = False
        elif not self._ignore_content and tag in self._SEPARATOR_TAGS:
            self._parts.append(" ")

    def handle_data(self, data: str) -> None:
        """Collect visible text."""
        if not self._ignore_content:
            self._parts.append(data)

    def get_text(self) -> str:
        """Return the collected visible text."""
        return "".join(self._parts)


def _clean_entity_value(value: str) -> str | None:
    """Remove HTML and treat feed placeholder text as unavailable."""
    parser = _EntityValueHTMLParser()
    parser.feed(value)
    parser.close()
    text = re.sub(r"\s+", " ", parser.get_text()).strip()
    return None if text in {"", "--"} else text


def _coerce_numeric(value: object) -> int | float | None:
    """Convert numeric feed values, including numeric strings, to numbers."""
    if isinstance(value, str):
        value = _clean_entity_value(value)
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            try:
                return float(value)
            except ValueError:
                return None
    return None


async def async_setup_platform(
    hass: HomeAssistant, config, async_add_entities, discovery_info=None
):
    """Deprecated setup - not used when using config entries."""
    return


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
):
    """Set up the sensor from a config entry."""

    entry_data = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if not entry_data:
        _LOGGER.error("MtnPowder entry data not found for %s", entry.entry_id)
        return

    coordinator = entry_data.get("coordinator")
    mountains = entry_data.get("mountains", entry.data.get("mountains"))

    if mountains:
        for mountain in mountains:
            sensors = [MtnPowderSensor(coordinator, mountain, ("operating_status",))]
            # SnowReport keys that are simple values (not dict or list)
            snow_keys = [
                "BaseConditions",
                "Report",
                "AdditionalText",
                "News",
                "Alert",
                "StormRadar",
                "StormRadarButtonText",
                "SafetyReport",
                "SafetyReportFrench",
                "LiftNotification",
                "StormTotalCM",
                "AnnualAverageSnowfallCm",
                "SnowBaseRangeCM",
                "SeasonTotalCm",
                "SecondarySeasonTotalCm",
                "OpenTerrainHectares",
                "TotalTerrainHectares",
                "TotalOpenTrails",
                "TotalTrails",
                "TotalTrailsMakingSnow",
                "GroomedTrails",
                "TotalOpenLifts",
                "TotalLifts",
                "TotalOpenActivities",
                "TotalActivities",
                "TotalOpenParks",
                "TotalParks",
                "OpenNightParks",
                "TotalNightParks",
                "TotalParkFeatures",
                "OpenNightTrails",
                "TotalNightTrails",
                "GroomingActive",
                "SnowMakingActive",
                "TotalHalfpipes",
                "OpenHalfpipes",
            ]
            for key in snow_keys:
                sensors.append(
                    MtnPowderSensor(coordinator, mountain, ("snow_report", key))
                )

            # MountainAreas sensors
            resort_data = next(
                item for item in coordinator.data["Resorts"] if item["Name"] == mountain
            )
            mountain_areas = resort_data.get("MountainAreas", [])
            for area in mountain_areas:
                sensors.append(
                    MtnPowderSensor(coordinator, mountain, ("area", area["Name"]))
                )

            # Trails sensors
            for area in mountain_areas:
                for trail in area.get("Trails", []):
                    sensors.append(
                        MtnPowderSensor(
                            coordinator,
                            mountain,
                            ("trail", area["Name"], trail["Name"]),
                        )
                    )

            # Lifts sensors
            for area in mountain_areas:
                for lift in area.get("Lifts", []):
                    sensors.append(
                        MtnPowderSensor(
                            coordinator,
                            mountain,
                            ("lift", area["Name"], lift["Name"]),
                        )
                    )

            # Activities sensors
            for area in mountain_areas:
                for activity in area.get("Activities", []):
                    sensors.append(
                        MtnPowderSensor(
                            coordinator,
                            mountain,
                            ("activity", area["Name"], activity["Name"]),
                        )
                    )

            async_add_entities(sensors, True)

            # Add update tracking sensors
            async_add_entities(
                [
                    MtnPowderSensor(coordinator, mountain, ("stats", "updates_today")),
                    MtnPowderSensor(
                        coordinator, mountain, ("stats", "no_updates_today")
                    ),
                ],
                True,
            )


class MtnPowderSensor(CoordinatorEntity, SensorEntity, RestoreEntity):
    """Sensor representing MtnPowder data."""

    def __init__(
        self, coordinator: DataUpdateCoordinator, mountain: str, sensor_type: tuple
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._mountain = mountain
        self._sensor_type = sensor_type
        if sensor_type[0] == "operating_status":
            self._attr_name = "Operating Status"
            self._attr_unique_id = f"{mountain}_operating_status"
        elif sensor_type[0] == "snow_report":
            key = sensor_type[1]
            # Add spaces between words
            display_key = re.sub(r"([a-z])([A-Z])", r"\1 \2", key)
            display_key = re.sub(r"\s+(?:CM|Cm|Hectacres|Hectares)$", "", display_key)
            self._attr_name = display_key
            self._attr_unique_id = f"{mountain}_snow_report_{key}"
            # Add unit_of_measurement for known units
            if key.endswith("In"):
                self._attr_device_class = SensorDeviceClass.PRECIPITATION
                self._attr_state_class = SensorStateClass.MEASUREMENT
                self._attr_native_unit_of_measurement = "in"
            elif key.endswith(("CM", "Cm")):
                self._attr_device_class = SensorDeviceClass.PRECIPITATION
                self._attr_state_class = SensorStateClass.MEASUREMENT
                self._attr_native_unit_of_measurement = "cm"
            elif "Acres" in key:
                self._attr_device_class = SensorDeviceClass.AREA
                self._attr_state_class = SensorStateClass.MEASUREMENT
                self._attr_native_unit_of_measurement = "acre"
            elif "Hectares" in key:
                self._attr_device_class = SensorDeviceClass.AREA
                self._attr_state_class = SensorStateClass.MEASUREMENT
                self._attr_native_unit_of_measurement = "ha"
            elif key in _SNOW_REPORT_COUNT_KEYS:
                self._attr_state_class = SensorStateClass.MEASUREMENT
        elif sensor_type[0] == "area":
            area_name = sensor_type[1]
            self._attr_name = "Open Trails"
            self._attr_unique_id = (
                f"{mountain}_area_{area_name.replace(' ', '_').lower()}"
            )
            self._attr_state_class = SensorStateClass.MEASUREMENT
        elif sensor_type[0] == "trail":
            area_name = sensor_type[1]
            trail_name = sensor_type[2]
            self._attr_name = trail_name
            self._attr_icon = "mtnpowder:trail-unknown-closed"
            self._attr_unique_id = f"{mountain}_trail_{area_name.replace(' ', '_').lower()}_{trail_name.replace(' ', '_').lower()}"
        elif sensor_type[0] == "lift":
            area_name = sensor_type[1]
            lift_name = sensor_type[2]
            self._attr_name = f"{lift_name} Lift"
            self._attr_icon = "mtnpowder:lift"
            self._attr_unique_id = f"{mountain}_lift_{area_name.replace(' ', '_').lower()}_{lift_name.replace(' ', '_').lower()}"
        elif sensor_type[0] == "activity":
            area_name = sensor_type[1]
            activity_name = sensor_type[2]
            self._attr_name = activity_name
            self._attr_icon = "mtnpowder:activity-general-closed"
            self._attr_unique_id = f"{mountain}_activity_{area_name.replace(' ', '_').lower()}_{activity_name.replace(' ', '_').lower()}"
        elif sensor_type[0] == "stats":
            stat_type = sensor_type[1]
            display_name = stat_type.replace("_", " ").title()
            self._attr_name = display_name
            self._attr_unique_id = f"{mountain}_{stat_type}"
            self._attr_state_class = SensorStateClass.MEASUREMENT
        self._attr_native_value = None
        self._attr_extra_state_attributes = {}

    @property
    def available(self):
        """Return if the sensor is available."""
        return self.coordinator.data is not None

    async def async_added_to_hass(self):
        """Handle entity being added to hass."""
        await super().async_added_to_hass()
        if (
            self._sensor_type[0] in {"area", "trail", "lift", "activity"}
            and self.entity_id is not None
        ):
            assign_entity_to_area(
                self.hass,
                self.entity_id,
                self._mountain,
                self._sensor_type[1],
            )
        if not self.coordinator.data:
            return
        self._handle_coordinator_update()

    def _handle_coordinator_update(self) -> None:
        resort = next(
            item
            for item in self.coordinator.data["Resorts"]
            if item["Name"] == self._mountain
        )
        if not resort:
            self._attr_native_value = None
        else:
            if self._sensor_type[0] == "operating_status":
                self._attr_native_value = resort.get("OperatingStatus")
            elif self._sensor_type[0] == "snow_report":
                key = self._sensor_type[1]
                snow_report = resort["SnowReport"]
                value = snow_report[key]
                if (
                    getattr(self, "_attr_state_class", None)
                    == SensorStateClass.MEASUREMENT
                ):
                    self._attr_native_value = _coerce_numeric(value)
                elif isinstance(value, str) and len(value) > 255:
                    self._attr_native_value = value[:252] + "..."
                else:
                    self._attr_native_value = value
            elif self._sensor_type[0] == "area":
                area_name = self._sensor_type[1]
                mountain_areas = resort.get("MountainAreas", [])
                area = next((a for a in mountain_areas if a["Name"] == area_name), None)
                if area:
                    self._attr_native_value = _coerce_numeric(
                        area.get("OpenTrailsCount", 0)
                    )
                    self._attr_extra_state_attributes = {
                        "total_trails_count": area.get("TotalTrailsCount"),
                        "last_update": area.get("LastUpdate"),
                    }
                else:
                    self._attr_native_value = None
                    self._attr_extra_state_attributes = {}
            elif self._sensor_type[0] == "trail":
                area_name = self._sensor_type[1]
                trail_name = self._sensor_type[2]
                mountain_areas = resort.get("MountainAreas", [])
                area = next((a for a in mountain_areas if a["Name"] == area_name), None)
                if area:
                    trails = area.get("Trails", [])
                    trail = next((t for t in trails if t["Name"] == trail_name), None)
                    if trail:
                        value = trail.get("StatusEnglish", "unknown")
                        if isinstance(value, str):
                            value = _clean_entity_value(value)
                        difficulty = trail.get("Difficulty")
                        difficulty_name = (
                            difficulty.strip().casefold()
                            if isinstance(difficulty, str)
                            else ""
                        )
                        if "terrain park" in difficulty_name:
                            difficulty_icon = "park"
                        elif "extreme" in difficulty_name:
                            difficulty_icon = "extreme"
                        elif "expert" in difficulty_name:
                            difficulty_icon = "expert"
                        elif "intermediate" in difficulty_name:
                            difficulty_icon = "intermediate"
                        elif "easy" in difficulty_name:
                            difficulty_icon = "easy"
                        else:
                            difficulty_icon = "unknown"
                        trail_status = (
                            "open"
                            if isinstance(value, str)
                            and value.strip().casefold().startswith("open")
                            else "closed"
                        )
                        self._attr_icon = (
                            f"mtnpowder:trail-{difficulty_icon}-{trail_status}"
                        )
                        if isinstance(value, str) and len(value) > 255:
                            self._attr_native_value = value[:252] + "..."
                        else:
                            self._attr_native_value = value
                        self._attr_extra_state_attributes = {
                            "difficulty": trail.get("Difficulty"),
                            "snow_making": trail.get("SnowMaking"),
                            "grooming": trail.get("Grooming"),
                            "night_skiing": trail.get("NightSkiing"),
                            "moguls": trail.get("Moguls"),
                            "glades": trail.get("Glades"),
                            "touring": trail.get("Touring"),
                            "nordic": trail.get("Nordic"),
                            "terrain_park_on_run": trail.get("TerrainParkOnRun"),
                            "run_of_the_day": trail.get("RunOfTheDay"),
                            "trail_summary": trail.get("TrailSummary"),
                            "terrain_park_features": trail.get("TerrainParkFeatures"),
                            "update_date": trail.get("UpdateDate"),
                        }
                    else:
                        self._attr_native_value = None
                        self._attr_extra_state_attributes = {}
                else:
                    self._attr_native_value = None
                    self._attr_extra_state_attributes = {}
            elif self._sensor_type[0] == "lift":
                area_name = self._sensor_type[1]
                lift_name = self._sensor_type[2]
                mountain_areas = resort.get("MountainAreas", [])
                area = next(
                    (areas for areas in mountain_areas if areas["Name"] == area_name),
                    None,
                )
                if area:
                    lifts = area.get("Lifts", [])
                    lift = next(
                        (lift for lift in lifts if lift["Name"] == lift_name), None
                    )
                    if lift:
                        value = lift.get("StatusEnglish", "unknown")
                        if isinstance(value, str):
                            value = _clean_entity_value(value)
                        lift_type = lift.get("LiftType", "")
                        lift_description = f"{lift_type} {lift_name}".casefold()
                        lift_kind = (
                            "gondola"
                            if any(
                                type_term in lift_description
                                for type_term in (
                                    "gondola",
                                    "cable car",
                                    "tram",
                                    "funitel",
                                    "cabriolet",
                                )
                            )
                            else "chairlift"
                        )
                        lift_status = (
                            "open"
                            if isinstance(value, str)
                            and value.strip().casefold().startswith("open")
                            else "closed"
                        )
                        self._attr_icon = f"mtnpowder:{lift_kind}-{lift_status}"
                        if isinstance(value, str) and len(value) > 255:
                            self._attr_native_value = value[:252] + "..."
                        else:
                            self._attr_native_value = value
                        self._attr_extra_state_attributes = {
                            k: v
                            for k, v in lift.items()
                            if k not in ("Status", "StatusEnglish", "Id")
                        }
                    else:
                        self._attr_native_value = None
                        self._attr_extra_state_attributes = {}
                else:
                    self._attr_native_value = None
                    self._attr_extra_state_attributes = {}
            elif self._sensor_type[0] == "activity":
                area_name = self._sensor_type[1]
                activity_name = self._sensor_type[2]
                mountain_areas = resort.get("MountainAreas", [])
                area = next((a for a in mountain_areas if a["Name"] == area_name), None)
                if area:
                    activities = area.get("Activities", [])
                    activity = next(
                        (act for act in activities if act["Name"] == activity_name),
                        None,
                    )
                    if activity:
                        value = activity.get("StatusEnglish", "unknown")
                        if isinstance(value, str):
                            value = _clean_entity_value(value)
                        activity_icon = _activity_icon_type(activity_name)
                        activity_status = (
                            "open"
                            if isinstance(value, str)
                            and value.strip().casefold().startswith("open")
                            else "closed"
                        )
                        self._attr_icon = (
                            f"mtnpowder:activity-{activity_icon}-{activity_status}"
                        )

                        if isinstance(value, str) and len(value) > 255:
                            self._attr_native_value = value[:252] + "..."
                        else:
                            self._attr_native_value = value
                        self._attr_extra_state_attributes = {
                            k: v
                            for k, v in activity.items()
                            if k not in ("Status", "StatusEnglish", "Id")
                        }
                    else:
                        self._attr_native_value = None
                        self._attr_extra_state_attributes = {}
                else:
                    self._attr_native_value = None
                    self._attr_extra_state_attributes = {}
            elif self._sensor_type[0] == "stats":
                stat_type = self._sensor_type[1]
                stats = resort.get("stats", {})
                self._attr_native_value = _coerce_numeric(stats.get(stat_type, 0))
                self._attr_extra_state_attributes = {}
            else:
                self._attr_native_value = None
                self._attr_extra_state_attributes = {}
            if isinstance(self._attr_native_value, str):
                self._attr_native_value = _clean_entity_value(self._attr_native_value)
        self.async_write_ha_state()
