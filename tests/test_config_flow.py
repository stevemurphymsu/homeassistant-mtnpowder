"""Tests for MtnPowder configuration flows."""

import asyncio
from unittest.mock import AsyncMock, Mock

from custom_components.mtnpowder import config_flow
from custom_components.mtnpowder.config_flow import (
    MtnPowderFlowHandler,
    MtnPowderOptionsFlow,
)


def test_config_flow_aborts_when_entry_already_exists(monkeypatch):
    """Test setup cannot create a second integration entry."""
    monkeypatch.setattr(
        MtnPowderFlowHandler,
        "_async_current_entries",
        Mock(return_value=[Mock()]),
    )
    flow = MtnPowderFlowHandler()

    result = asyncio.run(flow.async_step_user())

    assert result["type"] == "abort"
    assert result["reason"] == "single_instance_allowed"


def test_initial_config_title_separates_multiple_mountains(monkeypatch):
    """Test multiple selected mountains have a readable config entry title."""
    monkeypatch.setattr(
        MtnPowderFlowHandler,
        "_async_current_entries",
        Mock(return_value=[]),
    )
    flow = MtnPowderFlowHandler()

    result = asyncio.run(flow.async_step_user({"mountains": ["Stratton", "Blue"]}))

    assert result["title"] == "Stratton, Blue"
    assert result["data"] == {"mountains": ["Stratton", "Blue"]}


def test_options_flow_displays_and_saves_mountain_selection(monkeypatch):
    """Test options allow changing the active mountain selection."""
    entry = Mock(data={"mountains": ["Old Mountain"]}, options={})
    flow = MtnPowderOptionsFlow()
    flow.hass = Mock()
    flow.handler = "entry"
    flow.hass.config_entries.async_get_known_entry.return_value = entry
    get_choices = AsyncMock(return_value=["Old Mountain", "New Mountain"])
    monkeypatch.setattr(config_flow, "_get_mountain_choices", get_choices)

    form = asyncio.run(flow.async_step_init())

    get_choices.assert_awaited_once_with(flow.hass, ["Old Mountain"])
    mountains_field = next(
        field for field in form["data_schema"].schema if field.schema == "mountains"
    )
    assert mountains_field.default() == ["Old Mountain"]

    selected_mountains = ["Stratton", "Blue"]
    result = asyncio.run(flow.async_step_init({"mountains": selected_mountains}))

    assert result["type"] == "create_entry"
    assert result["data"] == {"mountains": selected_mountains}
    flow.hass.config_entries.async_update_entry.assert_called_once_with(
        entry,
        title="Stratton, Blue",
        options={"mountains": selected_mountains},
    )
