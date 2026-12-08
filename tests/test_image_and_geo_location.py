"""Test MtnPowder image and geolocation feed parsing."""

import asyncio
from types import SimpleNamespace
from unittest.mock import Mock

from custom_components.mtnpowder.const import DOMAIN
from custom_components.mtnpowder.geo_location import _parking_locations
from custom_components.mtnpowder.geo_location import (
    async_setup_entry as async_setup_geo_location,
)
from custom_components.mtnpowder.image import (
    _image_sources,
    async_setup_entry as async_setup_image,
)


def test_image_sources_include_thumbnails_and_direct_images():
    """Test image entities are built only from image URLs."""
    resort = {
        "LayoutOptions": {
            "Maps": [
                {
                    "Title": "Trail Map",
                    "MapType": "image",
                    "MapUrl": "https://example.test/trail-map.png",
                    "ThumbnailUrl": "https://example.test/trail-map-thumb",
                },
                {
                    "Title": "Interactive Map",
                    "MapType": "image",
                    "MapUrl": "https://example.test/interactive-map",
                    "ThumbnailUrl": None,
                },
                {
                    "Title": "PDF Map",
                    "MapType": "pdf",
                    "MapUrl": "https://example.test/trail-map.pdf",
                    "ThumbnailUrl": None,
                },
            ]
        },
        "ParkingAreasMapUrl": "https://example.test/parking.png",
    }

    assert _image_sources(resort) == [
        (
            "map_0_thumbnail",
            "Trail Map Thumbnail",
            "https://example.test/trail-map-thumb",
        ),
        ("map_0", "Trail Map", "https://example.test/trail-map.png"),
        ("parking_areas_map", "Parking Areas Map", "https://example.test/parking.png"),
    ]


def test_parking_locations_require_valid_coordinate_pairs():
    """Test parking locations with missing or invalid coordinates are skipped."""
    resort = {
        "ParkingLots": [
            {
                "Name": "Main Lot",
                "Lat": "43.1",
                "Lng": "-72.9",
                "SanityID": "main",
            },
            {"Name": "Missing Longitude", "Lat": 43.1},
            {"Name": "Out of Range", "Lat": 91, "Lng": 0},
            {"Name": "Not Numeric", "Lat": "--", "Lng": 0},
        ]
    }

    assert _parking_locations(resort) == [
        ("main", "Main Lot", 43.1, -72.9),
    ]


def test_platforms_create_entities_for_selected_resorts(monkeypatch):
    """Test setup creates image and location entities for selected mountains."""
    monkeypatch.setattr("homeassistant.components.image.get_async_client", Mock())
    feed = {
        "Resorts": [
            {
                "Name": "Stratton",
                "LayoutOptions": {
                    "Maps": [
                        {
                            "Title": "Trail Map",
                            "MapType": "image",
                            "MapUrl": "https://example.test/trail-map.png",
                            "ThumbnailUrl": "https://example.test/trail-map-thumb.png",
                        }
                    ]
                },
                "ParkingAreasMapUrl": "https://example.test/parking.png",
                "ParkingLots": [
                    {
                        "Name": "Main Lot",
                        "Lat": 43.1,
                        "Lng": -72.9,
                        "SanityID": "main",
                    }
                ],
            },
            {
                "Name": "Other Resort",
                "LayoutOptions": {
                    "Maps": [
                        {
                            "Title": "Other Map",
                            "ThumbnailUrl": "https://example.test/other.png",
                        }
                    ]
                },
                "ParkingLots": [
                    {"Name": "Other Lot", "Lat": 40, "Lng": -70},
                ],
            },
        ]
    }
    coordinator = SimpleNamespace(data=feed)
    hass = SimpleNamespace(
        data={
            DOMAIN: {
                "entry": {
                    "coordinator": coordinator,
                    "mountains": ["Stratton"],
                }
            }
        }
    )
    entry = SimpleNamespace(entry_id="entry", data={"mountains": ["Stratton"]})
    images = []
    locations = []

    asyncio.run(async_setup_image(hass, entry, images.extend))
    asyncio.run(async_setup_geo_location(hass, entry, locations.extend))

    assert [entity.image_url for entity in images] == [
        "https://example.test/trail-map-thumb.png",
        "https://example.test/trail-map.png",
        "https://example.test/parking.png",
    ]
    assert len(locations) == 1
    assert locations[0].name == "Stratton Main Lot"
    assert locations[0].latitude == 43.1
    assert locations[0].longitude == -72.9
