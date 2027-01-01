"""Read-only views of one coherent device snapshot."""

import time

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.helpers.entity import EntityCategory

from .localthings_energy_journal import PERIODS
from .localthings_energy_push import PROFILES
from .localthings_energy_power import display_power

KEYS = [
    "status",
    "energy",
    "average",
    "native",
    "preferred",
    "age",
    "interval",
    "quality",
    "confirmed_total",
]
KEYS += [f"{metric}_{period}" for period in PERIODS for metric in ("kwh", "cost")]


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Value(entry, key) for key in KEYS])


class Value(SensorEntity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, entry, key):
        self.rt = entry.runtime_data
        self.key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = {
            "identifiers": {("localthings_energy", entry.entry_id)},
            "name": "LocalThings Energy " + entry.title,
        }
        if key in ("native", "average", "preferred"):
            self._attr_device_class = SensorDeviceClass.POWER
            self._attr_native_unit_of_measurement = "W"
            self._attr_suggested_display_precision = 2
        if key.startswith("kwh_") or key in ("energy", "confirmed_total"):
            self._attr_device_class = SensorDeviceClass.ENERGY
            self._attr_native_unit_of_measurement = "Wh" if key == "energy" else "kWh"
            self._attr_suggested_display_precision = 6
        if key == "confirmed_total":
            self._attr_entity_registry_enabled_default = False
            self._attr_state_class = SensorStateClass.TOTAL
        if key.startswith("cost_"):
            self._attr_native_unit_of_measurement = self.rt.currency
            self._attr_suggested_display_precision = 4
        if key in ("status", "quality", "age", "interval"):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if key in ("age", "interval"):
            self._attr_native_unit_of_measurement = "s"

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.rt.listeners.add(self.async_write_ha_state)
        self.async_on_remove(
            lambda: self.rt.listeners.discard(self.async_write_ha_state)
        )

    @property
    def native_value(self):
        rt = self.rt
        r = rt.reader
        k = self.key
        result = r.snapshot()
        if k == "status":
            return rt.error or (
                "native_measurement" if r.native is not None
                else (result.reason if result else r.status)
            )
        if rt.error:
            return None
        if k == "confirmed_total":
            return None  # intentionally unavailable in this alpha
        if k.startswith(("kwh_", "cost_")):
            metric, period = k.split("_", 1)
            return rt.totals.get(period, (None, None))[int(metric == "cost")]
        if k == "age":
            return (
                max(0, int(time.time()) - rt.stream.last.received)
                if rt.stream.last
                else None
            )
        if k == "interval":
            return rt.stream.observed_interval()
        if k == "native":
            return r.native
        if k == "preferred":
            return display_power(rt.power())
        if k == "quality":
            return rt.power_details()[2]
        if not result:
            return None
        if k == "average":
            return display_power(result.experimental_w)
        if k == "energy" and result.reason not in (
            "stale_receipt",
            "stale_measurement",
            "conflict",
            "invalid_clock",
            "measurement_after_receipt",
        ):
            return rt.stream.last.wh
        return None

    @property
    def available(self):
        return self.native_value is not None

    @property
    def extra_state_attributes(self):
        rt = self.rt
        if self.key.startswith(("kwh_", "cost_")):
            pair = rt.totals.get(self.key.split("_", 1)[1])
            return (
                {"samples": pair[2], "unpriced": pair[3], "estimated": True}
                if pair
                else {}
            )
        if self.key == "energy":
            last = rt.stream.last
            if last is None or self.native_value is None:
                return {}
            return {"measurement_unix": last.measured, "receipt_unix": last.received}
        if self.key == "preferred":
            value, source, quality, estimated = rt.power_details()
            last = rt.stream.last
            return {
                "power_source": source,
                "power_quality": quality,
                "estimated": estimated,
                "reference_validated": False,
                "measurement_unix": last.measured if last and source in (
                    "experimental_energy_interval", "verified_energy_window"
                ) else None,
                "receipt_unix": int(rt.reader.native_ts) if source == "native" else (
                    last.received if last and value is not None else None
                ),
            }
        if self.key == "interval":
            return {"expected_interval_seconds": rt.stream.cadence(),
                    "configured_interval_seconds": rt.stream.interval}
        if self.key != "status":
            return {}
        return {
            "source": "push"
            if rt.push
            else "direct"
            if rt.cfg.get("direct")
            else "bridge",
            "migration": rt.migration,
            "last_measurement_unix": rt.stream.last.measured
            if rt.stream.last
            else None,
            "last_receipt_unix": rt.stream.last.received if rt.stream.last else None,
            "expected_interval_seconds": rt.stream.cadence(),
            "observed_interval_seconds": rt.stream.observed_interval(),
            "measurement_delay_seconds": (
                rt.stream.last.received - rt.stream.last.measured
                if rt.stream.last else None
            ),
            "last_connection": rt.push.status if rt.push else rt.reader.status,
            "read_status": rt.reader.status,
            "energy_status": (rt.reader.snapshot().reason if rt.reader.snapshot()
                              else rt.reader.status),
            "localthings_version": rt.version,
            "known_profile": rt.version in PROFILES,
            "accepted_since_start": rt.stream.accepted,
            "duplicates": rt.stream.duplicates,
            "rejected": rt.stream.rejected,
            "power_jump": rt.jump,
            "operating_hint": rt.mode,
            "csv_exported": rt.exported,
            "subscription": rt.push.status if rt.push else None,
            "dropped": rt.push.dropped if rt.push else 0,
            "empty_messages": rt.reader.empty_messages,
            "last_empty_received_unix": rt.reader.last_empty_received,
            "push_attached": bool(rt.push.bound) if rt.push else None,
            "push_reconnects": max(0, rt.push.attach_count - 1) if rt.push else None,
            "push_subscribe_failures": rt.push.subscribe_failures if rt.push else None,
            # Historical display only; never part of power or energy state.
            "last_valid_power": rt.historical_power(),
        }
