"""Fixed-path, opt-in LocalThings reads. No access to pairing data."""

import asyncio
import time

from .localthings_energy_power import evaluate_power
from .localthings_energy_stream import HREF, PREFIX, Stream, scaled

INTERVAL = 300


class Reader:
    def __init__(self, hass, device, experimental):
        self.hass = hass
        self.device = device
        self.stream = Stream(experimental)
        self.lock = asyncio.Lock()
        self.next_read = 0
        self.last_capture = float("-inf")
        self.failures = 0
        self.status = "waiting"
        self.native = None
        self.usable = False
        self.empty_messages = 0
        self.last_empty_received = None

    @property
    def native(self):
        if self._native is not None and 0 <= time.time() - self.native_ts <= 1200:
            return self._native
        return None

    @native.setter
    def native(self, value):
        self._native = value
        self.native_ts = time.time()

    def invalidate(self):
        """Transport or resource failure: fail closed on both channels."""
        self.native = None
        self.usable = False

    def consume(self, response, now):
        if not isinstance(response, dict) or response.get("href") != HREF:
            self.invalidate()
            return "invalid_response"
        if response.get("actual_href", HREF) != HREF or response.get("code") != "2.05":
            self.invalidate()
            return "read_rejected"
        return self.consume_rep(response.get("rep"), now)

    def consume_rep(self, rep, now):
        # Native power and interval energy are independent fields. Missing fields
        # are not a new reading; do not renew or clear the other channel.
        if not isinstance(rep, dict):
            self.invalidate()
            return "invalid_response"
        rt = rep.get("rt")
        if rt is not None and (
            not isinstance(rt, list) or PREFIX + "energyconsumption" not in rt
        ):
            self.invalidate()
            return "wrong_resource"
        native_present = any(PREFIX + k in rep for k in (
            "instantaneousPower", "instantaneousPowerUnit"
        ))
        energy_present = any(PREFIX + k in rep for k in (
            "cumulativePower", "cumulativeUnit", "cumulativeDateUTC"
        ))
        if native_present:
            raw = scaled(
                rep.get(PREFIX + "instantaneousPower"),
                rep.get(PREFIX + "instantaneousPowerUnit"),
                "w",
            )
            self.native = evaluate_power(
                native_w=raw, native_received_ts=now, now_ts=now
            ).native_w
            self.native_ts = now
        if not energy_present:
            if native_present:
                return "native_only" if self.native is not None else "invalid_native"
            # A valid metadata-only packet is not an energy measurement.
            self.empty_messages += 1
            self.last_empty_received = now
            return "no_energy_fields"
        outcome = self.stream.ingest(
            rep.get(PREFIX + "cumulativePower"),
            rep.get(PREFIX + "cumulativeUnit"),
            rep.get(PREFIX + "cumulativeDateUTC"),
            now,
            now,
        )
        self.usable = outcome in ("accepted", "duplicate") and not self.stream.conflict
        if self.stream.conflict:
            return "conflict"
        return outcome

    async def refresh(self):
        if self.lock.locked() and self.status == "observing":
            return
        async with self.lock:
            if time.monotonic() < self.next_read:
                return
            self.status = "reading"
            services = self.hass.services
            if not services.has_service("localthings", "read_resource"):
                self.invalidate()
                self.status = "service_missing"
                self.next_read = time.monotonic() + 30
                return
            try:
                async with asyncio.timeout(25):
                    response = await services.async_call(
                        "localthings",
                        "read_resource",
                        {"device_id": self.device, "href": HREF},
                        blocking=True,
                        return_response=True,
                    )
            except TimeoutError:
                self.invalidate()
                self.status = "timeout"
            except Exception:  # noqa: BLE001 - contain third-party exceptions without private details
                # The upstream exception can contain private endpoint details.
                self.invalidate()
                self.status = "read_failed"
            else:
                self.status = self.consume(response, int(time.time()))
            if self.status in ("accepted", "duplicate", "native_only", "no_energy_fields"):
                self.failures = 0
            else:
                self.failures = min(3, self.failures + 1)
            self.next_read = time.monotonic() + min(
                1800, getattr(self, "interval", INTERVAL) * 2**self.failures
            )

    def snapshot(self):
        if self.usable:
            return self.stream.result(int(time.time()))
        return None

    async def observe_once(self, context):
        """One user-initiated observation only. No recurring subscriptions."""
        if self.lock.locked() or time.monotonic() - self.last_capture < 300:
            return "busy"
        async with self.lock:
            self.last_capture = time.monotonic()
            self.status = "observing"
            self.native = None
            self.usable = False
            try:
                async with asyncio.timeout(150):
                    response = await self.hass.services.async_call(
                        "localthings",
                        "observe_resource",
                        {"device_id": self.device, "href": HREF, "duration": 120},
                        blocking=True,
                        return_response=True,
                        context=context,
                    )
            except asyncio.CancelledError:
                self.status = "cancelled"
                raise
            except TimeoutError:
                self.status = "timeout"
            except Exception:  # noqa: BLE001 - contain third-party exceptions without private details
                self.status = "observation_failed"
            else:
                self.status = self.consume_pushes(response, int(time.time()))
            self.next_read = time.monotonic() + INTERVAL
            return self.status

    def consume_pushes(self, data, now):
        self.native = None
        self.usable = False
        if (
            not isinstance(data, dict)
            or data.get("href") != HREF
            or data.get("actual_href", HREF) != HREF
            or data.get("session_dropped")
            or data.get("truncated")
            or not isinstance(data.get("notifications"), list)
        ):
            return "incomplete_observation"
        outcome = "no_energy_push"
        for item in data["notifications"]:
            rep = item.get("rep") if isinstance(item, dict) else None
            if not isinstance(rep, dict) or not any(
                PREFIX + k in rep for k in ("instantaneousPower", "cumulativePower")
            ):
                continue
            outcome = self.consume_rep(rep, now)
        return outcome
