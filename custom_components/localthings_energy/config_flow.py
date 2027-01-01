"""Configure an existing LocalThings device with a read-only source."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import selector

from . import DOMAIN
from .setup_discovery import abort_reason, inventory, labels


async def _inventory(hass):
    """Read registry entries and cached LocalThings capabilities; never probe."""
    from homeassistant import loader

    upstream = hass.config_entries.async_entries("localthings")
    energy = hass.config_entries.async_entries(DOMAIN)
    components = await loader.async_get_custom_components(hass)
    component = components.get("localthings")
    version = str(component.version) if component else "unknown"
    registry = er.async_get(hass)
    devices = dr.async_get(hass)
    # Use the registry's public entry lookup, not its deprecated mapping.
    # Older multi-entry devices may occur more than once.
    candidates = {
        device.id: device
        for entry in upstream
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id)
    }
    return inventory(
        candidates.values(),
        lambda device_id: er.async_entries_for_device(registry, device_id),
        upstream,
        energy,
        hass.data.get("localthings", {}),
        version,
        hass.services.has_service("localthings", "read_resource"),
        hass.states.get,
    )


class EnergyFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Settings()

    async def async_step_user(self, user_input=None):
        """One device per entry preserves entity IDs and per-device journals."""
        if not self.hass.config_entries.async_entries("localthings"):
            return self.async_abort(reason="localthings_required")
        rows = await _inventory(self.hass)
        ready = [c for c, configured in rows if not configured and c.sources]
        if not ready:
            return self.async_abort(reason=abort_reason(rows))
        if (user_input is None and len(ready) == 1) or user_input is not None:
            selected = ready[0].device_id if user_input is None else user_input.get("device")
            if selected in {c.device_id for c in ready}:
                self._device_id = selected
                self._source_entry_id = next(c.source_entry_id for c in ready
                                             if c.device_id == selected)
                await self.async_set_unique_id(selected)
                self._abort_if_unique_id_configured()
                return await self.async_step_source()
            errors = {"device": "device_changed"}
        else:
            errors = {}
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required("device"): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[{"value": id_, "label": label}
                                 for id_, label in labels(ready).items()],
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            }),
            description_placeholders={"count": str(len(ready))},
            errors=errors,
        )

    async def _selected(self):
        """Revalidate every submitted form; registry and capabilities can change."""
        rows = await _inventory(self.hass)
        return next((c for c, configured in rows
                     if c.device_id == self._device_id and c.source_entry_id == self._source_entry_id
                     and not configured and c.sources), None)

    async def async_step_source(self, user_input=None):
        selected = await self._selected()
        if selected is None:
            return self.async_abort(reason="device_changed")
        errors = {}
        if user_input is not None:
            source = user_input.get("source")
            if source not in selected.sources:
                errors["source"] = "source_changed"
            else:
                self._source = source
                self._experimental = user_input.get("experimental") is True
                if source == "bridge":
                    return await self._finish()
                return await self.async_step_consent()
        return self.async_show_form(
            step_id="source",
            data_schema=vol.Schema({
                vol.Required("source", default=selected.recommended): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=list(selected.sources), translation_key="energy_source",
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Required("experimental", default=False): bool,
            }),
            description_placeholders={"device": selected.name},
            errors=errors,
        )

    async def async_step_consent(self, user_input=None):
        selected = await self._selected()
        if (selected is None or self._source not in selected.sources
                or selected.source_entry_id != self._source_entry_id):
            return self.async_abort(reason="device_changed")
        errors = {}
        if user_input is not None:
            if user_input.get("accept") is True:
                return await self._finish()
            errors["accept"] = "consent_required"
        return self.async_show_form(
            step_id="consent",
            data_schema=vol.Schema({vol.Required("accept", default=False): bool}),
            description_placeholders={"device": selected.name},
            errors=errors,
        )

    async def _finish(self):
        selected = await self._selected()
        if (selected is None or self._source not in selected.sources
                or selected.source_entry_id != self._source_entry_id):
            return self.async_abort(reason="device_changed")
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=selected.name,
            data={
                "device": selected.device_id,
                "source": self._source,
                "direct": self._source != "bridge",
                "push": self._source == "push",
                "experimental": self._experimental,
                "cadence": 0,  # learn actual spacing; never assume 900/910
                "poll": 300,
                "rate": -1,
                "currency": "EUR",
                "confirmed": False,
                "import_legacy": False,
            },
        )


class Settings(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        data = {**self.config_entry.data, **self.config_entry.options}
        errors = {}
        current_source = data.get("source") or (
            "push" if data.get("push") else "direct" if data.get("direct") else "bridge"
        )
        if user_input is not None:
            selected = user_input["source"]
            if selected != current_source:
                rows = await _inventory(self.hass)
                candidate = next((c for c, _ in rows if c.device_id == data["device"]), None)
                if candidate is None or selected not in candidate.sources:
                    errors["source"] = "source_changed"
                elif selected != "bridge" and user_input.get("transport_ack") is not True:
                    errors["transport_ack"] = "consent_required"
            if user_input["cadence"] and user_input["cadence"] < 60:
                errors["cadence"] = "interval"
            if user_input["rate"] < 0 and user_input["rate"] != -1:
                errors["rate"] = "invalid_rate"
            if not errors:
                return self.async_create_entry(
                    title="", data={**{k: v for k, v in user_input.items() if k != "transport_ack"},
                                    "confirmed": False}
                )

        def field(name, default):
            return vol.Required(name, default=data.get(name, default))

        schema = vol.Schema(
            {
                field("source", current_source): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=["bridge", "direct", "push"], translation_key="energy_source",
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                field("experimental", False): bool,
                field("import_legacy", False): bool,
                vol.Required("transport_ack", default=False): bool,
                field("cadence", 910): vol.All(
                    vol.Coerce(int), vol.Range(min=0, max=1800)
                ),
                field("poll", 300): vol.All(
                    vol.Coerce(int), vol.Range(min=60, max=900)
                ),
                field("rate", -1): vol.All(
                    vol.Coerce(float), vol.Range(min=-1, max=10000)
                ),
                field("currency", "EUR"): vol.In(
                    [
                        "EUR",
                        "USD",
                        "GBP",
                        "CHF",
                        "CAD",
                        "AUD",
                        "JPY",
                        "SEK",
                        "NOK",
                        "DKK",
                        "PLN",
                    ]
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
