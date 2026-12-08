"""Helpers for assigning MtnPowder entities to Home Assistant areas."""

import logging
import re

from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)


def _format_area_name(area_name: str) -> str:
    """Add spaces between lower-case and upper-case characters."""
    return re.sub(r"([a-z])([A-Z])", r"\1 \2", area_name)


def get_mountain_area_names(feed: dict, mountain: str) -> set[str]:
    """Return generated and legacy area names for a mountain in the feed."""
    resort = next(
        (item for item in feed.get("Resorts", []) if item.get("Name") == mountain),
        None,
    )
    if resort is None:
        return set()

    source_names = {
        area.get("Name")
        for area in resort.get("MountainAreas", [])
        if isinstance(area.get("Name"), str)
    }
    conditions = resort.get("CurrentConditions", {})
    if isinstance(conditions, dict):
        source_names.update(name for name in conditions if isinstance(name, str))

    return {
        f"{mountain} {name}"
        for source_name in source_names
        for name in {source_name, _format_area_name(source_name)}
    }


def cleanup_removed_mountains(
    hass: HomeAssistant,
    config_entry_id: str,
    mountain_area_names: dict[str, set[str]],
    *,
    removing_config_entry: bool = False,
) -> None:
    """Remove stale mountain entities and delete their now-empty areas."""
    entity_registry = er.async_get(hass)
    removed_mountains = set(mountain_area_names)
    entries = er.async_entries_for_config_entry(entity_registry, config_entry_id)
    area_registry = ar.async_get(hass)
    areas = list(area_registry.async_list_areas())
    area_names_by_id = {area.id: area.name for area in areas}
    names_to_remove = set().union(*mountain_area_names.values())
    area_ids = set()
    for entry in entries:
        mountain = next(
            (
                name
                for name in removed_mountains
                if entry.unique_id.startswith(f"{name}_")
            ),
            None,
        )
        if mountain is not None:
            if (
                entry.area_id is not None
                and area_names_by_id.get(entry.area_id) in mountain_area_names[mountain]
            ):
                area_ids.add(entry.area_id)
            entity_registry.async_remove(entry.entity_id)

    area_ids.update(area.id for area in areas if area.name in names_to_remove)

    devices = dr.async_get(hass).devices.values()
    entities = entity_registry.entities.values()
    for area_id in area_ids:
        if any(entity.area_id == area_id for entity in entities):
            continue
        if any(
            device.area_id == area_id
            and (not removing_config_entry or device.config_entries - {config_entry_id})
            for device in devices
        ):
            continue
        area_registry.async_delete(area_id)


def assign_entity_to_area(
    hass: HomeAssistant, entity_id: str, mountain: str, area_name: str
) -> None:
    """Assign an unassigned entity to a mountain area."""
    entity_registry = er.async_get(hass)
    entity_entry = entity_registry.async_get(entity_id)
    if entity_entry is None:
        _LOGGER.error("Cannot assign area to unregistered entity %s", entity_id)
        return

    area_registry = ar.async_get(hass)
    formatted_area_name = _format_area_name(area_name)
    target_area_name = f"{mountain} {formatted_area_name}"
    legacy_area_name = f"{mountain} {area_name}"

    if entity_entry.area_id is not None:
        current_area = area_registry.async_get_area(entity_entry.area_id)
        if (
            current_area is None
            or current_area.name != legacy_area_name
            or legacy_area_name == target_area_name
        ):
            return

        target_area = area_registry.async_get_area_by_name(target_area_name)
        if target_area is None:
            area_registry.async_update(entity_entry.area_id, name=target_area_name)
        elif target_area.id != entity_entry.area_id:
            entity_registry.async_update_entity(entity_id, area_id=target_area.id)
        return

    area = area_registry.async_get_or_create(target_area_name)
    entity_registry.async_update_entity(entity_id, area_id=area.id)
