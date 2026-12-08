"""Test MtnPowder sensor metadata and numeric values."""

import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass

from custom_components.mtnpowder import (
    async_remove_entry,
    async_setup,
    async_unload_entry,
    async_update_listener,
    entity_area,
)
from custom_components.mtnpowder.const import DOMAIN, ICON_JS_URL, ICON_URL
from custom_components.mtnpowder.sensor import (
    _ACTIVITY_ICON_KEYWORDS,
    MtnPowderSensor,
    async_setup_entry,
)
from custom_components.mtnpowder.weather import MtnPowderWeather


def test_numeric_sensors_are_graphable(monkeypatch):
    """Test that numeric feed values expose measurement state and numeric states."""
    data = {
        "Resorts": [
            {
                "Name": "Stratton",
                "SnowReport": {
                    "SeasonTotalCm": "14",
                    "TotalOpenTrails": "7",
                    "BaseConditions": "Machine Groomed",
                },
                "MountainAreas": [{"Name": "Lower Mountain", "OpenTrailsCount": "5"}],
                "stats": {"updates_today": 2},
            }
        ]
    }

    def create_sensor(sensor_type):
        sensor = MtnPowderSensor(Mock(data=data), "Stratton", sensor_type)
        monkeypatch.setattr(sensor, "async_write_ha_state", Mock())
        sensor._handle_coordinator_update()
        return sensor

    season_total = create_sensor(("snow_report", "SeasonTotalCm"))
    open_trails = create_sensor(("snow_report", "TotalOpenTrails"))
    area_trails = create_sensor(("area", "Lower Mountain"))
    updates = create_sensor(("stats", "updates_today"))
    base_conditions = create_sensor(("snow_report", "BaseConditions"))

    assert season_total.native_value == 14
    assert season_total.native_unit_of_measurement == "cm"
    assert season_total.state_class == SensorStateClass.MEASUREMENT
    assert open_trails.native_value == 7
    assert open_trails.state_class == SensorStateClass.MEASUREMENT
    assert area_trails.native_value == 5
    assert area_trails.state_class == SensorStateClass.MEASUREMENT
    assert updates.native_value == 2
    assert updates.state_class == SensorStateClass.MEASUREMENT
    assert base_conditions.state_class is None


def test_sensor_values_remove_html_and_empty_markers(monkeypatch):
    """Test entity values contain plain text and treat '--' as unavailable."""
    data = {
        "Resorts": [
            {
                "Name": "Stratton",
                "OperatingStatus": "<strong>Open</strong><br>today",
                "SnowReport": {
                    "BaseConditions": "<p>--</p>",
                    "News": "<div></div>",
                    "SeasonTotalCm": "<span>14</span>",
                },
                "MountainAreas": [
                    {
                        "Name": "Base",
                        "Trails": [
                            {
                                "Name": "Test Trail",
                                "Difficulty": "Easy",
                                "StatusEnglish": "<span>Open</span>",
                            }
                        ],
                    }
                ],
            }
        ]
    }

    def create_sensor(sensor_type):
        sensor = MtnPowderSensor(Mock(data=data), "Stratton", sensor_type)
        monkeypatch.setattr(sensor, "async_write_ha_state", Mock())
        sensor._handle_coordinator_update()
        return sensor

    operating_status = create_sensor(("operating_status",))
    base_conditions = create_sensor(("snow_report", "BaseConditions"))
    empty_news = create_sensor(("snow_report", "News"))
    season_total = create_sensor(("snow_report", "SeasonTotalCm"))
    trail = create_sensor(("trail", "Base", "Test Trail"))

    assert operating_status.native_value == "Open today"
    assert base_conditions.native_value is None
    assert empty_news.native_value is None
    assert season_total.native_value == 14
    assert trail.native_value == "Open"
    assert trail.icon == "mtnpowder:trail-easy-open"


def test_entity_names_omit_mountain_and_area_without_changing_unique_ids():
    """Test concise names while retaining the existing unique IDs."""
    sensor_cases = [
        (("operating_status",), "Operating Status", "Stratton_operating_status"),
        (
            ("snow_report", "SeasonTotalCm"),
            "Season Total",
            "Stratton_snow_report_SeasonTotalCm",
        ),
        (("area", "Base"), "Open Trails", "Stratton_area_base"),
        (
            ("trail", "Base", "Easy Trail"),
            "Easy Trail",
            "Stratton_trail_base_easy_trail",
        ),
        (
            ("lift", "Base", "Gondola Express"),
            "Gondola Express Lift",
            "Stratton_lift_base_gondola_express",
        ),
        (
            ("activity", "Base", "Tubing"),
            "Tubing",
            "Stratton_activity_base_tubing",
        ),
        (("stats", "updates_today"), "Updates Today", "Stratton_updates_today"),
    ]

    for sensor_type, expected_name, expected_unique_id in sensor_cases:
        sensor = MtnPowderSensor(Mock(), "Stratton", sensor_type)
        assert sensor.name == expected_name
        assert sensor.unique_id == expected_unique_id

    weather = MtnPowderWeather(Mock(), "Stratton", "Base")
    assert weather.name == "Weather"
    assert weather.unique_id == "Stratton_Base_weather"


def test_activity_icons_are_selected_from_activity_name(monkeypatch):
    """Test feed activity names map to custom icons for both status states."""
    activity_icons = {
        "Ice Skating": "skating",
        "Coca-Cola Tube Park": "tubing",
        "Snowshoeing": "snowshoe",
        "Snowmobile Tours": "snowmobile",
        "Training and Fitness Center": "fitness",
        "Nordic Center": "skiing",
        "Winter Tennis & Pickleball": "tennis",
        "Uphill Travel": "skiing",
        "Disc Golf": "golf",
        "Mountain Biking": "cycling",
        "CLIMB Indoor Rock Gym": "climbing",
        "Ziptrek Ecotours": "zipline",
        "Open Air Gondola": "gondola",
        "Scenic Chairlift Rides": "chairlift",
        "Food Trucks": "food",
        "Alpine Rental & Demo Center": "shop",
        "Silver Lake Ticket Office": "ticket",
        "Base to Base Shuttle": "shuttle",
        "Birds of Prey Show": "museum",
        "Horseback Riding": "horse",
        "360° Observation Tower": "viewpoint",
        "Arcade Virtual Reality Tremblant": "arcade",
        "Cocoon Crawl Playscape": "kids",
        "Winter Adventure Dining": "food",
        "Alpine Slide": "coaster",
        "Fire & Flavor Festival": "event",
        "Black Mountain Lodge": "lodging",
        "All Seasons Adventures": "tour",
        "Alpine Fairy Trail": "mountain",
        "Ball & Track": "adventure",
        "Studio Créatif": "art",
        "Lake Activities": "water",
        "Parc Plage": "water",
        "Wind Rider Triple Zips": "zipline",
        "Snowshoe Bike Park": "cycling",
        "Snowshoe Tommy's": "food",
        "An activity not listed in the feed": "general",
    }

    for activity_name, icon_type in activity_icons.items():
        for status in ("open", "closed"):
            coordinator = Mock(
                data={
                    "Resorts": [
                        {
                            "Name": "Stratton",
                            "MountainAreas": [
                                {
                                    "Name": "Base",
                                    "Activities": [
                                        {
                                            "Name": activity_name,
                                            "StatusEnglish": status,
                                        }
                                    ],
                                }
                            ],
                        }
                    ]
                }
            )
            sensor = MtnPowderSensor(
                coordinator, "Stratton", ("activity", "Base", activity_name)
            )
            monkeypatch.setattr(sensor, "async_write_ha_state", Mock())
            sensor._handle_coordinator_update()

            assert sensor.icon == f"mtnpowder:activity-{icon_type}-{status}"

    icon_script = (
        Path(__file__).parent.parent
        / "custom_components"
        / "mtnpowder"
        / "icons"
        / "custom_icons.js"
    ).read_text()
    expected_types = {icon_type for icon_type, _ in _ACTIVITY_ICON_KEYWORDS} | {
        "general"
    }
    for icon_map in ("activityPaths", "activityColors"):
        icon_map_contents = icon_script.split(f"const {icon_map} = {{", maxsplit=1)[
            1
        ].split("\n};", maxsplit=1)[0]
        registered_types = {
            line.strip().split(":", maxsplit=1)[0]
            for line in icon_map_contents.splitlines()
            if ":" in line
        }
        assert expected_types <= registered_types


def test_trails_and_lifts_have_fallback_icons_before_first_update():
    """Test trail and lift entities have fallback icons before first update."""
    coordinator = Mock(data=None)
    trail = MtnPowderSensor(coordinator, "Stratton", ("trail", "Base", "Test Trail"))
    lift = MtnPowderSensor(coordinator, "Stratton", ("lift", "Base", "Test Lift"))
    activity = MtnPowderSensor(
        coordinator, "Stratton", ("activity", "Base", "Test Activity")
    )

    assert trail.icon == "mtnpowder:trail-unknown-closed"
    assert lift.icon == "mtnpowder:lift"
    assert activity.icon == "mtnpowder:activity-general-closed"


def test_lift_icons_reflect_type_and_status(monkeypatch):
    """Test lift icons distinguish chairlifts and gondolas by open state."""
    lift_icons = {
        ("6 Chair", "chairlift"),
        ("Cabriolet", "gondola"),
        ("Double", "chairlift"),
        ("Funitel", "gondola"),
        ("Gondola", "gondola"),
        ("High-Speed 6 Chair", "chairlift"),
        ("High-Speed Quad", "chairlift"),
        ("Magic Carpet", "chairlift"),
        ("Quad Chair", "chairlift"),
        ("Rope Tow", "chairlift"),
        ("Shuttle", "chairlift"),
        ("Sled", "chairlift"),
        ("T-Bar", "chairlift"),
        ("Tram", "gondola"),
        ("Triple Chair", "chairlift"),
    }

    for lift_type, lift_kind in lift_icons:
        for status in ("open", "closed"):
            coordinator = Mock(
                data={
                    "Resorts": [
                        {
                            "Name": "Stratton",
                            "MountainAreas": [
                                {
                                    "Name": "Base",
                                    "Lifts": [
                                        {
                                            "Name": "Test Lift",
                                            "LiftType": lift_type,
                                            "StatusEnglish": status,
                                        }
                                    ],
                                }
                            ],
                        }
                    ]
                }
            )
            sensor = MtnPowderSensor(
                coordinator, "Stratton", ("lift", "Base", "Test Lift")
            )
            monkeypatch.setattr(sensor, "async_write_ha_state", Mock())
            sensor._handle_coordinator_update()

            assert sensor.icon == f"mtnpowder:{lift_kind}-{status}"


def test_trail_icons_match_difficulty_and_status(monkeypatch):
    """Test trail icons match each difficulty and open state."""
    trail_difficulties = {
        "Easy": "easy",
        "Intermediate": "intermediate",
        "Expert": "expert",
        "Extreme Terrain": "extreme",
        "Terrain Park": "park",
        "Unknown": "unknown",
    }

    for difficulty, difficulty_icon in trail_difficulties.items():
        for status in ("open", "closed"):
            coordinator = Mock(
                data={
                    "Resorts": [
                        {
                            "Name": "Stratton",
                            "MountainAreas": [
                                {
                                    "Name": "Base",
                                    "Trails": [
                                        {
                                            "Name": "Test Trail",
                                            "Difficulty": difficulty,
                                            "StatusEnglish": status,
                                        }
                                    ],
                                }
                            ],
                        }
                    ]
                }
            )
            sensor = MtnPowderSensor(
                coordinator, "Stratton", ("trail", "Base", "Test Trail")
            )
            monkeypatch.setattr(sensor, "async_write_ha_state", Mock())
            sensor._handle_coordinator_update()

            assert sensor.icon == f"mtnpowder:trail-{difficulty_icon}-{status}"


def test_custom_icon_js_is_registered(monkeypatch):
    """Test Home Assistant serves and registers the integration's custom icons."""
    hass = Mock()
    hass.data = {}
    hass.http.async_register_static_paths = AsyncMock()
    add_extra_js_url = Mock()
    monkeypatch.setattr(
        "custom_components.mtnpowder.add_extra_js_url", add_extra_js_url
    )

    asyncio.run(async_setup(hass, {}))

    config = hass.http.async_register_static_paths.await_args.args[0][0]
    assert config.url_path == ICON_URL
    assert not list(Path(config.path).glob("*.svg"))
    assert (Path(config.path) / "custom_icons.js").is_file()
    add_extra_js_url.assert_called_once_with(hass, ICON_JS_URL)


def test_assign_entity_to_area_preserves_existing_assignments(monkeypatch):
    """Test new entities are assigned to mountain areas without overriding users."""
    entity_entry = Mock(area_id=None)
    entity_registry = Mock()
    entity_registry.async_get.return_value = entity_entry
    area = Mock(id="area-id")
    area_registry = Mock()
    area_registry.async_get_or_create.return_value = area
    monkeypatch.setattr(entity_area.er, "async_get", Mock(return_value=entity_registry))
    monkeypatch.setattr(entity_area.ar, "async_get", Mock(return_value=area_registry))
    hass = Mock()

    entity_area.assign_entity_to_area(hass, "sensor.test_trail", "Stratton", "Base")

    area_registry.async_get_or_create.assert_called_once_with("Stratton Base")
    entity_registry.async_update_entity.assert_called_once_with(
        "sensor.test_trail", area_id="area-id"
    )

    entity_entry.area_id = "user-selected-area"
    entity_area.assign_entity_to_area(hass, "sensor.test_trail", "Stratton", "Base")

    area_registry.async_get_or_create.assert_called_once()
    entity_registry.async_update_entity.assert_called_once()


def test_assign_entity_to_area_formats_and_renames_camel_case(monkeypatch):
    """Test legacy area names are updated with spaces while preserving IDs."""
    entity_entry = Mock(area_id="old-area-id")
    entity_registry = Mock()
    entity_registry.async_get.return_value = entity_entry
    old_area = Mock()
    old_area.id = "old-area-id"
    old_area.name = "Stratton MidMountain"
    area_registry = Mock()
    area_registry.async_get_area.return_value = old_area
    area_registry.async_get_area_by_name.return_value = None
    monkeypatch.setattr(entity_area.er, "async_get", Mock(return_value=entity_registry))
    monkeypatch.setattr(entity_area.ar, "async_get", Mock(return_value=area_registry))

    entity_area.assign_entity_to_area(
        Mock(), "sensor.weather", "Stratton", "MidMountain"
    )

    area_registry.async_update.assert_called_once_with(
        "old-area-id", name="Stratton Mid Mountain"
    )


def test_cleanup_removed_mountains_preserves_occupied_and_other_mountain_areas(
    monkeypatch,
):
    """Test cleanup removes stale entities and only empty mountain areas."""
    removed_entity = SimpleNamespace(
        entity_id="sensor.big_trail",
        unique_id="Big_trail_base_trail",
        area_id="big-base",
    )
    other_mountain_entity = SimpleNamespace(
        entity_id="sensor.big_mountain_trail",
        unique_id="Big Mountain_trail_base_trail",
        area_id="big-mountain-base",
    )
    manually_assigned_entity = SimpleNamespace(
        entity_id="sensor.big_custom_activity",
        unique_id="Big_activity_base_custom",
        area_id="manual-area",
    )
    unrelated_entity = SimpleNamespace(
        entity_id="sensor.other",
        unique_id="other_sensor",
        area_id=None,
    )
    entity_registry = Mock()
    entity_registry.entities = {
        removed_entity.entity_id: removed_entity,
        other_mountain_entity.entity_id: other_mountain_entity,
        manually_assigned_entity.entity_id: manually_assigned_entity,
        unrelated_entity.entity_id: unrelated_entity,
    }

    def remove_entity(entity_id):
        entity_registry.entities.pop(entity_id)

    entity_registry.async_remove.side_effect = remove_entity
    entries = [removed_entity, other_mountain_entity, manually_assigned_entity]
    monkeypatch.setattr(
        entity_area.er,
        "async_get",
        Mock(return_value=entity_registry),
    )
    monkeypatch.setattr(
        entity_area.er,
        "async_entries_for_config_entry",
        Mock(return_value=entries),
    )

    areas = [
        SimpleNamespace(id="big-base", name="Big Base"),
        SimpleNamespace(id="big-summit", name="Big Summit"),
        SimpleNamespace(id="big-mountain-base", name="Big Mountain Base"),
        SimpleNamespace(id="manual-area", name="User's Area"),
    ]
    area_registry = Mock()
    area_registry.async_list_areas.return_value = areas
    monkeypatch.setattr(entity_area.ar, "async_get", Mock(return_value=area_registry))
    device_registry = Mock()
    device_registry.devices = {
        "device": SimpleNamespace(area_id="big-base"),
    }
    monkeypatch.setattr(entity_area.dr, "async_get", Mock(return_value=device_registry))

    entity_area.cleanup_removed_mountains(
        Mock(),
        "entry",
        {"Big": {"Big Base", "Big Summit"}},
    )

    entity_registry.async_remove.assert_has_calls(
        [
            call(removed_entity.entity_id),
            call(manually_assigned_entity.entity_id),
        ]
    )
    area_registry.async_delete.assert_called_once_with("big-summit")


def test_full_removal_cleans_areas_after_owned_devices_are_removed(monkeypatch):
    """Test full entry removal ignores its own devices but preserves shared ones."""
    entity = SimpleNamespace(
        entity_id="sensor.big_trail",
        unique_id="Big_trail_base_trail",
        area_id="big-base",
    )
    entity_registry = Mock(entities={entity.entity_id: entity})
    entity_registry.async_remove.side_effect = lambda entity_id: (
        entity_registry.entities.pop(entity_id)
    )
    monkeypatch.setattr(entity_area.er, "async_get", Mock(return_value=entity_registry))
    monkeypatch.setattr(
        entity_area.er,
        "async_entries_for_config_entry",
        Mock(return_value=[entity]),
    )
    areas = [
        SimpleNamespace(id="big-base", name="Big Base"),
        SimpleNamespace(id="big-summit", name="Big Summit"),
    ]
    area_registry = Mock()
    area_registry.async_list_areas.return_value = areas
    monkeypatch.setattr(entity_area.ar, "async_get", Mock(return_value=area_registry))
    device_registry = Mock()
    device_registry.devices = {
        "owned-device": SimpleNamespace(
            area_id="big-base",
            config_entries={"entry"},
        ),
        "shared-device": SimpleNamespace(
            area_id="big-summit",
            config_entries={"entry", "other-entry"},
        ),
    }
    monkeypatch.setattr(entity_area.dr, "async_get", Mock(return_value=device_registry))

    entity_area.cleanup_removed_mountains(
        Mock(),
        "entry",
        {"Big": {"Big Base", "Big Summit"}},
        removing_config_entry=True,
    )

    area_registry.async_delete.assert_called_once_with("big-base")


def test_options_update_reloads_and_cleans_removed_mountain_areas(monkeypatch):
    """Test removed selections trigger cleanup after a successful reload."""
    coordinator = Mock(
        data={
            "Resorts": [
                {
                    "Name": "Old Mountain",
                    "MountainAreas": [{"Name": "MidMountain"}],
                    "CurrentConditions": {"MidMountain": {}},
                }
            ]
        }
    )
    entry = Mock(
        entry_id="entry",
        data={"mountains": ["Old Mountain"]},
        options={"mountains": ["New Mountain"]},
    )
    hass = Mock()
    hass.data = {
        DOMAIN: {
            "entry": {
                "coordinator": coordinator,
                "mountains": ["Old Mountain"],
            }
        }
    }
    hass.config_entries.async_reload = AsyncMock(return_value=True)
    cleanup = Mock()
    monkeypatch.setattr(
        "custom_components.mtnpowder.cleanup_removed_mountains", cleanup
    )

    asyncio.run(async_update_listener(hass, entry))

    hass.config_entries.async_reload.assert_awaited_once_with("entry")
    cleanup.assert_called_once_with(
        hass,
        "entry",
        {
            "Old Mountain": {
                "Old Mountain MidMountain",
                "Old Mountain Mid Mountain",
            }
        },
    )


def test_removing_integration_cleans_areas_after_unload(monkeypatch):
    """Test full config-entry removal cleans areas using data captured at unload."""
    coordinator = Mock(
        data={
            "Resorts": [
                {
                    "Name": "Stratton",
                    "MountainAreas": [{"Name": "MidMountain"}],
                    "CurrentConditions": {"MidMountain": {}},
                }
            ]
        }
    )
    coordinator.session.close = AsyncMock()
    hass = Mock()
    hass.data = {
        DOMAIN: {
            "entry": {
                "coordinator": coordinator,
                "mountains": ["Stratton"],
            }
        }
    }
    hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
    entry = Mock(entry_id="entry")
    cleanup = Mock()
    monkeypatch.setattr(
        "custom_components.mtnpowder.cleanup_removed_mountains", cleanup
    )

    assert asyncio.run(async_unload_entry(hass, entry))
    asyncio.run(async_remove_entry(hass, entry))

    cleanup.assert_called_once_with(
        hass,
        "entry",
        {
            "Stratton": {
                "Stratton MidMountain",
                "Stratton Mid Mountain",
            }
        },
        removing_config_entry=True,
    )
    assert hass.data[DOMAIN]["_pending_area_cleanup"] == {}


def test_snow_report_only_creates_metric_entities(sample_feed):
    """Test paired imperial values are excluded in favor of metric entities."""
    coordinator = Mock(data=sample_feed)
    entry = Mock(entry_id="entry", data={"mountains": ["Old Mountain"]})
    hass = Mock()
    hass.data = {
        DOMAIN: {
            "entry": {
                "coordinator": coordinator,
                "mountains": ["Stratton"],
            }
        }
    }
    entities = []

    def add_entities(new_entities, update_before_add=False):
        entities.extend(new_entities)

    asyncio.run(async_setup_entry(hass, entry, add_entities))
    sensors_by_id = {entity.unique_id: entity for entity in entities}

    measurement_pairs = {
        "OpenTerrainAcres": ("OpenTerrainHectares", "ha"),
        "TotalTerrainAcres": ("TotalTerrainHectares", "ha"),
        "StormTotalIn": ("StormTotalCM", "cm"),
        "AnnualAverageSnowfallIn": ("AnnualAverageSnowfallCm", "cm"),
        "SnowBaseRangeIn": ("SnowBaseRangeCM", "cm"),
        "SeasonTotalIn": ("SeasonTotalCm", "cm"),
        "SecondarySeasonTotalIn": ("SecondarySeasonTotalCm", "cm"),
    }
    for imperial_key, (metric_key, metric_unit) in measurement_pairs.items():
        assert f"Stratton_snow_report_{imperial_key}" not in sensors_by_id
        metric_sensor = sensors_by_id[f"Stratton_snow_report_{metric_key}"]
        assert metric_sensor.native_unit_of_measurement == metric_unit
        if metric_unit == "cm":
            assert metric_sensor.device_class == SensorDeviceClass.PRECIPITATION
        assert not metric_sensor.name.endswith((" CM", " Cm"))
