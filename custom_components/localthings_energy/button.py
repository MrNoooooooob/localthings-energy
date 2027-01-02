"""Bounded observation and local private CSV export."""

from homeassistant.components.button import ButtonEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import EntityCategory

from .localthings_energy_push import PROFILES


async def async_setup_entry(hass, entry, async_add_entities):
    rt = entry.runtime_data
    keys = ["export"]
    if rt.cfg.get("direct") and not rt.push:
        keys.append("capture")
    async_add_entities([Action(entry, k) for k in keys])


class Action(ButtonEntity):
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry, key):
        self.rt = entry.runtime_data
        self._attr_device_info = {
            "identifiers": {("localthings_energy", entry.entry_id)},
            "name": "LocalThings Energy " + entry.title,
        }
        self._attr_unique_id = (
            entry.entry_id + "_" + ("observe_once" if key == "capture" else key)
        )
        self._attr_translation_key = key
        self._attr_icon = (
            "mdi:file-delimited" if key == "export" else "mdi:timer-outline"
        )

    async def async_press(self):
        rt = self.rt
        if rt.lock.locked() or rt.closed:
            raise HomeAssistantError("busy")
        async with rt.lock:
            if self._attr_translation_key == "export":
                await rt.flush()
                await self.hass.async_add_executor_job(rt.journal.export)
                rt.exported = True
            else:
                if rt.version not in PROFILES:
                    raise HomeAssistantError("LocalThings Energy: unsupported_version")
                outcome = await rt.reader.observe_once(self._context)
                await rt.flush()
                if outcome in (
                    "busy",
                    "observation_failed",
                    "timeout",
                    "incomplete_observation",
                ):
                    raise HomeAssistantError(f"LocalThings Energy: {outcome}")
        for f in tuple(rt.listeners):
            f()
