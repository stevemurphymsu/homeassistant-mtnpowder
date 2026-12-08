"""Test MtnPowder YouTube camera discovery and area assignment."""

import asyncio
from types import SimpleNamespace

from custom_components.mtnpowder.camera import (
    MtnPowderYoutubeCamera,
    _matching_area,
    _youtube_video_id,
    async_setup_entry,
)
from custom_components.mtnpowder.const import DOMAIN


def test_youtube_video_id_only_accepts_single_video_urls():
    """Test recognized YouTube video URL forms and reject playlist URLs."""
    assert _youtube_video_id("https://www.youtube.com/watch?v=H-_sGi4Sbtk") == (
        "H-_sGi4Sbtk"
    )
    assert _youtube_video_id("https://youtu.be/H-_sGi4Sbtk") == "H-_sGi4Sbtk"
    assert (
        _youtube_video_id("https://www.youtube.com/playlist?list=PL1234567890") is None
    )
    assert _youtube_video_id("https://example.test/watch?v=H-_sGi4Sbtk") is None


def test_camera_name_matches_mountain_area_words():
    """Test exact word matching for area names, including camel-case feed names."""
    assert _matching_area("MidMountain Cam", ["Base", "Mid Mountain"]) == "Mid Mountain"
    assert _matching_area("Baseball Live", ["Base"]) is None


def test_camera_fetches_image_and_uses_response_content_type():
    """Test thumbnail bytes and the returned image content type."""

    class FakeResponse:
        headers = {"content-type": "image/png"}

        def raise_for_status(self):
            pass

        async def read(self):
            return b"thumbnail"

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

    class FakeSession:
        def get(self, url, timeout):
            assert url == "https://i.ytimg.com/vi/H-_sGi4Sbtk/hqdefault.jpg"
            return FakeResponse()

    camera = MtnPowderYoutubeCamera(
        "Stratton",
        "H-_sGi4Sbtk",
        "Base Cam",
        "https://www.youtube.com/watch?v=H-_sGi4Sbtk",
        "Base",
        FakeSession(),
    )

    assert asyncio.run(camera.async_camera_image()) == b"thumbnail"
    assert camera.content_type == "image/png"


def test_camera_setup_includes_example_and_named_feed_cameras():
    """Test YouTube cameras are created and assigned when their names match areas."""
    feed = {
        "Resorts": [
            {
                "Name": "Stratton",
                "MountainAreas": [{"Name": "Base"}, {"Name": "Summit"}],
                "CurrentConditions": {"Base": {}, "Summit": {}},
                "LayoutOptions": {
                    "AdditionalResources": [
                        {
                            "Title": "Summit Webcam",
                            "Url": "https://www.youtube.com/watch?v=abcdefghijk",
                        },
                        {
                            "Title": "Solitude Chatter",
                            "Url": "https://www.youtube.com/playlist?list=PL1234567890",
                        },
                    ]
                },
            }
        ]
    }
    hass = SimpleNamespace(
        data={
            DOMAIN: {
                "entry": {
                    "coordinator": SimpleNamespace(
                        data=feed, session=SimpleNamespace()
                    ),
                    "mountains": ["Stratton"],
                }
            }
        }
    )
    entry = SimpleNamespace(entry_id="entry", data={"mountains": ["Stratton"]})
    cameras = []

    asyncio.run(async_setup_entry(hass, entry, cameras.extend))

    by_id = {camera.unique_id: camera for camera in cameras}
    base_camera = by_id["Stratton_H-_sGi4Sbtk"]
    summit_camera = by_id["Stratton_abcdefghijk"]
    assert base_camera._area == "Base"
    assert base_camera._thumbnail_url == (
        "https://i.ytimg.com/vi/H-_sGi4Sbtk/hqdefault.jpg"
    )
    assert base_camera.extra_state_attributes["youtube_url"] == (
        "https://www.youtube.com/watch?v=H-_sGi4Sbtk"
    )
    assert summit_camera._area == "Summit"
    assert len(cameras) == 2
