"""Fresh real HA Core smoke test with a synthetic LocalThings test adapter.

Runs only inside a disposable, offline test container with a new temporary
config. Never installs the fixture into an existing HA instance.
"""
from __future__ import annotations

import asyncio
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

from homeassistant import bootstrap, loader
from homeassistant.const import __version__
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "localthings_energy"
PREFIX = "x.com.samsung.da."

# Deliberately synthetic: actual HA creates config entries and entity registry
# records. There is no session to a television, network access or credentials.
FIXTURE_FLOW = '''
from homeassistant import config_entries

class FixtureFlow(config_entries.ConfigFlow, domain="localthings"):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is None:
            return self.async_abort(reason="synthetic_only")
        await self.async_set_unique_id(user_input["label"])
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title=user_input["label"], data=user_input)
'''
FIXTURE = '''
import asyncio
import threading
import time
from types import SimpleNamespace
from homeassistant.helpers import device_registry as dr, entity_registry as er

class Session:
    supports_observe = True
    def __init__(self):
        self.subscribed = 0
        self.unsubscribed = 0
    def subscribe(self, path):
        assert path == ["energy", "consumption", "vs", "0"]
        self.subscribed += 1
    def unsubscribe(self, path):
        assert path == ["energy", "consumption", "vs", "0"]
        self.unsubscribed += 1

class Observe:
    def __init__(self):
        self._notify_cond = threading.Lock()
        self.tap = None
    def reserve_tap(self, href, *, limit, isolate):
        if self.tap is not None:
            return None
        self.tap = SimpleNamespace(items=[], dropped=0)
        return self.tap
    def release_tap(self, href, tap):
        assert tap is self.tap
        self.tap = None
    def start_tap(self, tap):
        assert tap is self.tap
    def coordinator_observes(self, href):
        return False

class Coordinator:
    def __init__(self, hass):
        self.hass = hass
        self._observe = Observe()
        self._session = Session()
        self._session_lock = asyncio.Lock()
    def has_href(self, href):
        return href == "/energy/consumption/vs/0"
    async def _retire_debug_relation(self, session, path, href):
        async with self._session_lock:
            if self._session is session:
                await self.hass.async_add_executor_job(session.unsubscribe, path)
    def replace_session(self):
        old = self._session
        self._session = Session()
        return old
    def send(self, rep):
        assert self._observe.tap is not None
        with self._observe._notify_cond:
            self._observe.tap.items.append((time.monotonic(), rep))

async def async_setup(hass, config):
    return True

async def async_setup_entry(hass, entry):
    label = entry.data["label"]
    dev = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={("localthings", label)},
        manufacturer="Synthetic fixture", model="TV fixture", name=label)
    reg = er.async_get(hass)
    tv = reg.async_get_or_create("media_player", "localthings", label+"_tv",
                                 config_entry=entry, device_id=dev.id,
                                 original_device_class="tv")
    hass.states.async_set(tv.entity_id, "on", {"device_class":"tv"})
    coordinator = Coordinator(hass)
    if entry.data["kind"] == "bridge":
        now = str(int(time.time()))
        for key, value, unit in [
            ("energy_wh", "17.5", "Wh"),
            ("measurement_time", now, None),
            ("received_time", now, None),
            ("native_power_w", "42", "W"),
        ]:
            ent = reg.async_get_or_create("sensor", "localthings",
                     label+"_tv_energy_"+key, config_entry=entry, device_id=dev.id)
            attrs = {"unit_of_measurement": unit} if unit else {}
            hass.states.async_set(ent.entity_id, value, attrs)
    hass.data.setdefault("localthings", {})[entry.entry_id] = coordinator
    return True

async def async_unload_entry(hass, entry):
    hass.data.get("localthings", {}).pop(entry.entry_id, None)
    return True
'''


def check(condition, name):
    if not condition:
        raise AssertionError(name)
    print("PASS:", name, flush=True)


def check_type(result, kind, step=None):
    if result["type"] != kind or (step and result.get("step_id") != step):
        # Only known result fields, not the contents of the entry or schema.
        raise AssertionError(f"Expected {kind}/{step}, got {result.get('type')}/{result.get('step_id')}/{result.get('reason')}")


async def start_entry(hass, label, kind):
    result = await hass.config_entries.flow.async_init(
        "localthings", context={"source": "user"}, data={"label": label, "kind": kind})
    check_type(result, "create_entry")
    await hass.async_block_till_done()
    return next(e for e in hass.config_entries.async_entries("localthings") if e.title == label)


def device_id(hass, entry):
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    if len(devices) != 1:
        raise AssertionError("Fixture must have exactly one device")
    return devices[0].id


def sensor_state(hass, entry, key):
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_{key}")
    state = hass.states.get(entity_id) if entity_id else None
    if state is None:
        raise AssertionError(f"Real HA entity missing: {key}")
    return state


async def pump(hass, entry):
    await entry.runtime_data.tick()
    await hass.async_block_till_done()


async def setup_tests(hass):
    flow = hass.config_entries.flow
    async def begin():
        return await flow.async_init(DOMAIN, context={"source": "user"})

    result = await begin()
    check_type(result, "abort")
    check(result.get("reason") == "localthings_required", "Missing LocalThings safely aborts")

    bridge = await start_entry(hass, "Fixture bridge", "bridge")
    check(bridge.state is ConfigEntryState.LOADED, "Synthetic source entry loaded by real Home Assistant")
    result = await begin()
    check_type(result, "form", "source")
    flow.async_abort(result["flow_id"])
    check(not hass.config_entries.async_entries(DOMAIN), "Single TV preselected; cancel does not create an entry")

    push = await start_entry(hass, "Fixture push", "push")
    result = await begin()
    check_type(result, "form", "user")
    result = await flow.async_configure(result["flow_id"], {"device":device_id(hass, bridge)})
    check_type(result, "form", "source")
    result = await flow.async_configure(result["flow_id"], {"source":"bridge", "experimental":True})
    check_type(result, "create_entry")
    await hass.async_block_till_done()
    entry = next(e for e in hass.config_entries.async_entries(DOMAIN) if e.data["device"] == device_id(hass, bridge))
    check(entry.state is ConfigEntryState.LOADED, "Multi-TV selection creates and loads a real Energy entry")
    check(not entry.data.get("direct") and not entry.data.get("push"), "Passive Bridge does not enable active access")
    await pump(hass, entry)
    check(float(sensor_state(hass, entry, "preferred").state) == 42.0, "Real HA Bridge native W output")
    check(float(sensor_state(hass, entry, "energy").state) == 17.5, "Real HA Bridge Wh output")
    check(not entry.data.get("confirmed"), "Confirmed statistics stay locked")
    jid = entry.entry_id
    before = sensor_state(hass, entry, "preferred").entity_id
    check((Path(hass.config.config_dir) / DOMAIN / (jid+".sqlite3")).is_file(), "Local journal created in temporary HA config")

    result = await begin()
    check_type(result, "form", "source")
    result = await flow.async_configure(result["flow_id"], {"source":"push", "experimental":True})
    check_type(result, "form", "consent")
    result = await flow.async_configure(result["flow_id"], {"accept":False})
    check_type(result, "form", "consent")
    check(len(hass.config_entries.async_entries(DOMAIN)) == 1, "Explicit consent is mandatory for Push")
    result = await flow.async_configure(result["flow_id"], {"accept":True})
    check_type(result, "create_entry")
    await hass.async_block_till_done()
    p = next(e for e in hass.config_entries.async_entries(DOMAIN) if e.data["device"] == device_id(hass, push))
    check(p.state is ConfigEntryState.LOADED, "Real HA loads second independent Energy entry")
    c = hass.data["localthings"][push.entry_id]
    check(c._session.subscribed == 1, "Synthetic Push attaches exactly once")
    c.send({PREFIX+"instantaneousPower":"0",PREFIX+"instantaneousPowerUnit":"W"})
    await pump(hass, p)
    check(float(sensor_state(hass, p, "preferred").state) == 0.0, "Actual entity preserves synthetic native zero")
    check(float(sensor_state(hass, entry, "preferred").state) == 42.0, "TV entries are isolated")
    old = c.replace_session()
    await pump(hass, p)
    check(sensor_state(hass, p, "preferred").state in ("unknown","unavailable"), "Synthetic session replacement invalidates live power")
    check(p.runtime_data.last_valid_power is not None and c._session.subscribed == 1, "Historical power retained and synthetic reattach succeeds")
    c.send({PREFIX+"instantaneousPower":"37",PREFIX+"instantaneousPowerUnit":"W"})
    await pump(hass, p)
    check(float(sensor_state(hass,p,"preferred").state) == 37.0, "New synthetic session recovers valid native reading")
    result = await begin()
    check_type(result, "abort")
    check(result.get("reason") == "all_configured", "Duplicate entries prevented in actual HA flow")
    old_rt = p.runtime_data
    await hass.config_entries.async_unload(p.entry_id)
    await hass.async_block_till_done()
    check(old_rt.closed and c._observe.tap is None and c._session.unsubscribed == 1, "Actual HA unload releases synthetic subscription")
    check(await hass.config_entries.async_reload(entry.entry_id), "Actual HA reload succeeds")
    await hass.async_block_till_done()
    await pump(hass, entry)
    check(sensor_state(hass, entry, "preferred").entity_id == before, "Entity identity is stable across reload")
    check((Path(hass.config.config_dir) / DOMAIN / (jid+".sqlite3")).is_file(), "Journal remains after reload")
    print("PASS: Fresh actual HA setup with synthetic LocalThings adapter", flush=True)


async def unknown_version_test(hass):
    await start_entry(hass, "Fixture unsupported", "push")
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source":"user"})
    check_type(result, "abort")
    check(result.get("reason") == "unsupported_version", "Unknown LocalThings version fails closed in actual HA flow")
    check(not hass.config_entries.async_entries(DOMAIN), "Unsupported version creates no Energy entry")


async def main(case):
    check(__version__ == "2026.12.4", "Exact HA Core version")
    with tempfile.TemporaryDirectory(prefix="localthings-energy-ci-") as directory:
        root = Path(directory)
        components = root / "custom_components"
        components.mkdir()
        shutil.copytree(ROOT / "custom_components" / DOMAIN, components / DOMAIN)
        fixture = components / "localthings"
        fixture.mkdir()
        (fixture / "__init__.py").write_text(FIXTURE)
        (fixture / "config_flow.py").write_text(FIXTURE_FLOW)
        (fixture / "manifest.json").write_text(json.dumps({
            "domain":"localthings", "name":"Synthetic LocalThings CI fixture",
            "codeowners":[], "config_flow":True,
            "documentation":"https://github.com/mbillow/localthings",
            "iot_class":"local_push", "version":{"unknown": "2027.1.1", "calver": "2027.1.0", "standard": "0.45.0"}[case],
        }))
        hass = HomeAssistant(str(root))
        loader.async_setup(hass)
        hass.config.skip_pip = True
        cfg = {"homeassistant": {"name":"CI fixture","latitude":0,"longitude":0,
                                 "elevation":0,"time_zone":"UTC","unit_system":"metric",
                                 "currency":"EUR","country":"DE","language":"en"}}
        try:
            if await bootstrap.async_from_config_dict(cfg,hass) is not hass:
                raise RuntimeError("HA Core bootstrap failed")
            await hass.async_start()
            if case == "unknown":
                await unknown_version_test(hass)
            else:
                await setup_tests(hass)
        finally:
            await hass.async_stop(force=True)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv)>1 else "standard"))
