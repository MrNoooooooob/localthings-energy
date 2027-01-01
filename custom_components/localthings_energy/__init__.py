"""LocalThings Energy."""

from datetime import timedelta

from .localthings_energy_runtime import Runtime

DOMAIN = "localthings_energy"
PLATFORMS = ["sensor", "button"]


async def async_setup_entry(hass, entry):
    from homeassistant import loader
    from homeassistant.const import EVENT_HOMEASSISTANT_STOP
    from homeassistant.exceptions import ConfigEntryNotReady
    from homeassistant.helpers import device_registry as dr
    from homeassistant.helpers.event import async_track_time_interval

    device = dr.async_get(hass).async_get(entry.data["device"])
    from .setup_discovery import source_entries

    sources = source_entries(device, hass.config_entries.async_entries("localthings")) if device else []
    if len(sources) != 1:
        raise ConfigEntryNotReady("LocalThings source missing or ambiguous")
    component = (await loader.async_get_custom_components(hass)).get("localthings")
    version = str(component.version) if component else "unknown"
    path = hass.config.path(DOMAIN, entry.entry_id + ".sqlite3")
    runtime = Runtime(hass, entry, version, sources[0].entry_id, path)
    entry.runtime_data = runtime
    await runtime.start()
    try:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        runtime.cancel = async_track_time_interval(
            hass, runtime.tick, timedelta(seconds=15)
        )

        async def shutdown(event):
            await runtime.stop()

        entry.async_on_unload(
            hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, shutdown)
        )
        await runtime.tick()
    except BaseException:
        await runtime.stop()
        raise
    return True


async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.stop()
        return True
    return False
