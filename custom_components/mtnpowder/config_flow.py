"""Config flow for MtnPowder integration."""

from __future__ import annotations

import contextlib

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv

from . import MtnPowderCoordinator
from .const import DOMAIN


async def _get_mountain_choices(hass, include=()):
    """Fetch mountain names for a selection form."""
    coordinator = MtnPowderCoordinator(hass, None)
    try:
        await coordinator.async_refresh()
        feed = coordinator.data
    finally:
        with contextlib.suppress(Exception):
            await coordinator.session.close()

    choices = []
    if feed and isinstance(feed, dict) and "Resorts" in feed:
        for resort in feed["Resorts"]:
            name = resort.get("Name")
            if name and name not in choices:
                choices.append(name)

    for name in include:
        if name and name not in choices:
            choices.append(name)

    return choices or ["All"]


def _entry_mountains(entry: ConfigEntry) -> list[str]:
    """Return the active mountain selection for a config entry."""
    mountains = entry.options.get("mountains", entry.data.get("mountains", []))
    if isinstance(mountains, str):
        return [mountains]
    return list(mountains or [])


def _mountain_title(mountains: list[str]) -> str:
    """Return a readable config entry title for selected mountains."""
    return ", ".join(mountains) or "MtnPowder"


class MtnPowderFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the config flow for MtnPowder."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Handle the initial step where we let the user choose a mountain."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        if user_input is None:
            choices = await _get_mountain_choices(self.hass)
            schema = vol.Schema(
                {
                    vol.Required("mountains"): cv.multi_select(choices),
                }
            )
            return self.async_show_form(step_id="user", data_schema=schema)

        mountains = user_input.get("mountains", [])

        return self.async_create_entry(
            title=_mountain_title(mountains),
            data={"mountains": mountains},
        )

    @staticmethod
    @callback
    def async_get_options_flow(_config_entry: ConfigEntry) -> OptionsFlow:
        """Create the options flow for an existing config entry."""
        return MtnPowderOptionsFlow()


class MtnPowderOptionsFlow(config_entries.OptionsFlow):
    """Manage the mountains monitored by an existing config entry."""

    async def async_step_init(self, user_input=None):
        """Allow users to add or remove selected mountains."""
        if user_input is not None:
            mountains = user_input.get("mountains", [])
            self.hass.config_entries.async_update_entry(
                self.config_entry,
                title=_mountain_title(mountains),
                options=user_input,
            )
            return self.async_create_entry(title="", data=user_input)

        mountains = _entry_mountains(self.config_entry)
        choices = await _get_mountain_choices(self.hass, mountains)
        schema = vol.Schema(
            {
                vol.Required("mountains", default=mountains): cv.multi_select(choices),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
