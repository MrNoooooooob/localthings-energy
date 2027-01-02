"""Opt-in OBSERVE using the existing LocalThings session, never its credentials."""

import asyncio
import time

from .localthings_energy_stream import HREF

# Exact, source-reviewed upstream versions only; do not wildcard Calendar Versioning.
PROFILES = {"0.44.0": "tap-v1", "0.45.0": "tap-v1", "2027.1.0": "tap-v1"}
PATH = HREF.strip("/").split("/")


class Push:
    def __init__(self, hass, entry_id, version):
        self.hass = hass
        self.entry_id = entry_id
        self.version = version
        self.bound = None
        self.retry = 0
        self.started = 0
        self.dropped = 0
        self.status = "waiting_session"
        self.last_packet = 0
        self.attach_count = 0
        self.subscribe_failures = 0

    async def close(self):
        if not self.bound:
            return
        c, session, obs, tap, owned = self.bound
        self.bound = None
        try:
            if owned:
                await c._retire_debug_relation(session, PATH.copy(), HREF)
        finally:
            obs.release_tap(HREF, tap)

    async def attach(self, c):
        if self.version not in PROFILES:
            self.status = "unsupported_version"
            return
        if not all(
            hasattr(c, k)
            for k in (
                "_observe",
                "_session_lock",
                "_session",
                "_retire_debug_relation",
                "has_href",
            )
        ):
            self.status = "unsupported_api"
            return
        obs = c._observe
        if not all(
            hasattr(obs, k)
            for k in (
                "reserve_tap",
                "release_tap",
                "start_tap",
                "coordinator_observes",
                "_notify_cond",
            )
        ):
            self.status = "unsupported_api"
            return
        if hasattr(c, "tv_energy"):
            self.status = "use_bridge"
            return
        async with c._session_lock:
            session = c._session
            if session is None:
                self.status = "waiting_session"
                return
            if not getattr(session, "supports_observe", False) or not c.has_href(HREF):
                self.status = "observe_unavailable"
                return
            tap = obs.reserve_tap(HREF, limit=128, isolate=True)
            if tap is None:
                self.status = "tap_busy"
                return
            owned = False
            try:
                owned = not obs.coordinator_observes(HREF)
                obs.start_tap(tap)
                if owned:
                    job = self.hass.async_add_executor_job(
                        session.subscribe, PATH.copy()
                    )
                    try:
                        await asyncio.shield(job)
                    except asyncio.CancelledError:
                        await job
                        if c._session is session and not obs.coordinator_observes(HREF):
                            await self.hass.async_add_executor_job(
                                session.unsubscribe, PATH.copy()
                            )
                        raise
                self.bound = (c, session, obs, tap, owned)
                self.started = time.monotonic()
                self.last_packet = 0
                self.status = "subscribed"
                self.attach_count += 1
            except asyncio.CancelledError:
                raise
            except Exception:
                # The runtime contains the exception without leaking details.
                self.subscribe_failures += 1
                raise
            finally:
                if not self.bound:
                    obs.release_tap(HREF, tap)

    async def drain(self):
        now = time.monotonic()
        c = self.hass.data.get("localthings", {}).get(self.entry_id)
        if self.bound:
            prev, session, obs, tap, owned = self.bound
            if c is not prev or getattr(c, "_session", None) is not session:
                await self.close()
                self.retry = 0
                self.status = "session_changed"
        if c is None:
            self.status = "waiting_integration"
            return []
        if not self.bound and now >= self.retry:
            self.retry = now + 60
            await self.attach(c)
        if not self.bound:
            return []
        _, _, obs, tap, owned = self.bound
        with obs._notify_cond:
            items = tap.items[:]
            tap.items.clear()
            dropped = tap.dropped
            tap.dropped = 0
        if dropped:
            self.dropped += dropped
            self.status = "queue_overflow"
            return []
        if items:
            self.last_packet = items[-1][0]
            self.status = "receiving"
        elif owned and now - (self.last_packet or self.started) > 3900:
            await self.close()
            self.retry = now + 60
            self.status = "silent_session"
        return items
