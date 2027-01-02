"""One serial update loop per device, shared by every output entity."""

import asyncio
import itertools
import time
from collections import deque
from datetime import datetime
from decimal import Decimal

from .localthings_energy_journal import Journal
from .localthings_energy_power import display_power, evaluate_power, preferred_power
from .localthings_energy_push import PROFILES, Push
from .localthings_energy_reader import Reader
from .localthings_energy_stream import scaled


class Runtime:
    def __init__(self, hass, entry, version, source_id, path):
        self.hass = hass
        self.cfg = {**entry.data, **entry.options}
        # Alpha: a user checkbox is not independent measurement evidence.
        self.cfg["confirmed"] = False
        self.source_id = source_id
        self.migration = {"result": "disabled"}
        self.device = self.cfg["device"]
        self.version = version
        source = self.cfg.get("source")
        if source:
            self.cfg["push"] = source == "push"
            self.cfg["direct"] = source != "bridge"
        self.reader = Reader(hass, self.device, self.cfg["experimental"])
        self.reader.interval = self.cfg.get("poll", 300)
        self.stream = self.reader.stream
        self.stream.interval = self.cfg.get("cadence", 910)
        self.stream.on_sample = self.record
        self.push = Push(hass, source_id, version) if self.cfg.get("push") else None
        self.journal = Journal(path, hass.config.time_zone)
        self.pending = []
        self.totals = {}
        self.verified = None
        self.currency = self.cfg.get("currency", "EUR")
        self.lock = asyncio.Lock()
        self.closed = False
        self.listeners = set()
        self.history = deque(maxlen=400)
        self.last_date = None
        self.last_values = None
        self.previous_w = None
        self.jump = False
        self.error = None
        self.exported = False
        self.mode = "unclassified"
        self.now = 0
        self.storage_failed = False
        self.cancel = None
        self.last_valid_power = None

    async def start(self):
        run = self.hass.async_add_executor_job
        rows = await run(self.journal.init)
        if self.cfg.get("import_legacy"):
            import sqlite3

            from .localthings_energy_migration import migrate

            try:
                self.migration = await run(migrate, self.journal, self.source_id)
                rows = await run(self.journal.init)
            except (OSError, ValueError, sqlite3.Error):
                self.migration = {"result": "import_blocked"}
        self.journal.restore(self.stream, rows)
        cost = self.cfg.get("rate", -1)
        await run(
            self.journal.tariff,
            int(time.time()),
            None if cost < 0 else cost,
            self.currency,
        )
        await self.flush()

    def record(self, sample, bad):
        # A conflicting sample must retire its historical value immediately,
        # even if a later notification in the same drain clears stream.conflict.
        if bad:
            previous_power = self.last_valid_power
            if (previous_power is not None
                    and previous_power["source"] != "native"
                    and previous_power["measurement_unix"] == sample.measured):
                self.last_valid_power = None
        # Only label an interval covered by a consistent direct operating signal.
        mode = "unclassified"
        previous = self.stream.previous
        if previous and self.history and self.history[0][0] <= previous.measured:
            statuses = [(t, state) for t, state in self.history if t <= sample.measured]
            before = [
                i for i, (t, state) in enumerate(statuses) if t <= previous.measured
            ]
            if before:
                segment = statuses[before[-1] :]
                values = {state for t, state in segment}
                if (
                    len(values) == 1
                    and sample.measured - segment[-1][0] <= 45
                    and all(b[0] - a[0] <= 45 for a, b in itertools.pairwise(segment))
                ):
                    mode = segment[-1][1]
        seconds = sample.measured - previous.measured if previous else 0
        interval = self.stream.cadence()
        eligible = bool(
            interval
            and abs(seconds - interval) <= 5
            and sample.wh * 3600 <= 2000 * seconds
        )
        verified = False  # no validated model/window profile is released
        if not eligible:
            mode = "unclassified"
        self.pending.append((sample, bad, mode, verified))

    async def flush(self):
        run = self.hass.async_add_executor_job
        now = int(time.time())
        date = datetime.fromtimestamp(now, self.journal.tz).date()
        if self.pending or date != self.last_date or self.storage_failed:
            self.storage_failed = True
            batch = self.pending[:]
            if batch:
                await run(self.journal.commit, batch)
                del self.pending[: len(batch)]
            self.totals, self.verified = await run(
                self.journal.totals, now, self.currency
            )
            self.last_date = date
            self.storage_failed = False

    def bridge(self, now):
        from homeassistant.helpers import entity_registry as er

        from .localthings_energy_sources import resolve

        entries = er.async_entries_for_device(er.async_get(self.hass), self.device)
        ids = resolve(entries, self.device)
        r = self.reader
        r.native = None
        for e in entries:
            if e.platform != "localthings" or e.disabled_by is not None:
                continue
            s = self.hass.states.get(e.entity_id)
            if not s:
                continue
            if e.unique_id.endswith("_tv_energy_native_power_w"):
                w = scaled(s.state, s.attributes.get("unit_of_measurement"), "w")
                r.native = evaluate_power(
                    native_w=w,
                    now_ts=now,
                    native_received_ts=int(s.last_reported.timestamp()),
                ).native_w
                r.native_ts = int(s.last_reported.timestamp())
            if e.unique_id.endswith("_tv_energy_operating_state"):
                self.mode = {
                    "standby_reported": "standby",
                    "on": "active",
                    "active": "active",
                }.get(s.state, "unclassified")
        self.history.append((now, self.mode))
        states = [self.hass.states.get(i) for i in ids] if ids else []
        if not states or any(
            not s or s.state in ("unknown", "unavailable") for s in states
        ):
            r.status = "source_unavailable"
            r.usable = False
            return
        energy, m, t = states
        if abs((m.last_updated - t.last_updated).total_seconds()) > 5:
            r.usable = False
            r.status = "inconsistent_sources"
            return
        values = (
            energy.state,
            energy.attributes.get("unit_of_measurement"),
            m.state,
            t.state,
        )
        if self.last_values != values or not r.usable:
            r.status = self.stream.ingest(*values, now)
            self.last_values = values
            r.usable = (
                r.status in ("accepted", "duplicate") and not self.stream.conflict
            )

    def direct_mode(self, now):
        from homeassistant.helpers import entity_registry as er

        entries = er.async_entries_for_device(er.async_get(self.hass), self.device)
        for e in entries:
            if e.platform != "localthings" or e.disabled_by is not None:
                continue
            s = self.hass.states.get(e.entity_id)
            if not s:
                continue
            if e.entity_id.startswith("media_player.") and s.state in (
                "on",
                "playing",
                "paused",
                "idle",
            ):
                self.mode = "active"
            if e.unique_id.endswith("_tv_energy_operating_state") and s.state in (
                "standby_reported",
                "active",
            ):
                self.mode = "standby" if s.state == "standby_reported" else "active"
                break
        self.history.append((now, self.mode))

    async def update(self, manual=False):
        async with self.lock:
            if self.closed:
                return
            now = int(time.time())
            self.mode = "unclassified"
            r = self.reader
            if self.storage_failed:
                await self.flush()
            if self.cfg.get("direct") and self.version in PROFILES:
                self.direct_mode(now)
            if self.push:
                was_bound = self.push.bound
                packets = await self.push.drain()
                if self.push.bound is not was_bound:
                    r.usable = False
                    r.native = None
                    r.status = self.push.status
                if not self.push.bound:
                    r.usable = False
                    r.native = None
                    r.status = self.push.status
                if self.push.status == "queue_overflow":
                    r.status = self.push.status
                    r.native = None
                    r.usable = False
                for stamp, rep in packets:
                    if not isinstance(rep, dict):
                        continue
                    receipt = now - max(0, int(time.monotonic() - stamp))
                    outcome = r.consume_rep(rep, receipt)
                    if outcome == "no_energy_fields":
                        # Do not refresh measurement timestamps or erase a valid
                        # channel on metadata-only notifications.
                        if not r.usable and r.native is None:
                            r.status = outcome
                        continue
                    r.status = outcome
                    self.now = receipt
                if now - self.now > 1200:
                    r.native = None
            elif self.cfg.get("direct"):
                if self.version not in PROFILES:
                    r.invalidate()
                    r.status = "unsupported_version"
                elif not manual:
                    await r.refresh()
            else:
                self.bridge(now)
            await self.flush()
            self.error = None
            self.remember_power()
            power = self.power()
            if power is None:
                self.previous_w = None
                self.jump = False
            if power is not None and power != self.previous_w:
                self.jump = self.previous_w is not None and abs(
                    power - self.previous_w
                ) > max(Decimal(100), self.previous_w * 3)
                self.previous_w = power

    def historical_power(self):
        """Suppress contested history even when storage is temporarily failing."""
        last = self.stream.last
        previous = self.last_valid_power
        if (
            previous is not None
            and self.stream.conflict
            and last is not None
            and previous["source"] != "native"
            and previous["measurement_unix"] == last.measured
        ):
            self.last_valid_power = None
        return self.last_valid_power

    def remember_power(self):
        """Keep a historical diagnostic only; never feed it into live values.

        Called after a successful flush. Session invalidation and expiry still
        fail closed for live sensors. Conflicted interval evidence is retired.
        """
        self.historical_power()
        last = self.stream.last
        value, source, quality, estimated = self.power_details()
        if value is None:
            return
        if source == "native":
            measured = None  # native field has a receipt, no measurement timestamp
            received = int(self.reader.native_ts)
        elif last is not None:
            measured, received = last.measured, last.received
        else:
            return
        self.last_valid_power = {
            "value_w": float(display_power(value)),
            "source": source,
            "quality": quality,
            "estimated": estimated,
            "measurement_unix": measured,
            "receipt_unix": received,
            "historical_only": True,
        }

    def power_details(self):
        if self.error:
            return None, "unavailable", "unavailable", None
        r = self.reader
        return preferred_power(r.native, r.snapshot())

    def power(self):
        return self.power_details()[0]

    async def tick(self, *args):
        if self.lock.locked() or self.closed:
            return
        try:
            await self.update()
        except Exception:  # noqa: BLE001 - contain third-party exceptions without private details
            self.error = "storage_error" if self.storage_failed else "adapter_error"
        for f in tuple(self.listeners):
            f()

    async def stop(self):
        if self.closed:
            return
        if self.cancel:
            self.cancel()
        async with self.lock:
            self.closed = True
            try:
                if self.push:
                    await self.push.close()
            finally:
                await self.flush()
