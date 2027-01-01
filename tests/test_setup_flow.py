"""Isolated wizard control-flow tests with minimal HA/voluptuous test doubles.

These do not replace an actual Home Assistant config-flow or frontend test.
"""
import importlib
import sys
import types
import unittest
from unittest.mock import patch, AsyncMock
from test_release import pkg
from test_setup_discovery import sd

def mod(name, **kwargs):
    m=types.ModuleType(name)
    m.__dict__.update(kwargs)
    return m

class Flow:
    def __init_subclass__(cls, **kwargs): pass
    async def async_set_unique_id(self, value): self.uid=value
    def _abort_if_unique_id_configured(self): pass
    def async_show_form(self, **kw): return {"type":"form",**kw}
    def async_abort(self, **kw): return {"type":"abort",**kw}
    def async_create_entry(self, **kw): return {"type":"create_entry",**kw}

vol=mod("voluptuous",Schema=lambda v:v,Required=lambda key,**kw:key,
        All=lambda *a:a,Coerce=lambda a:a,Range=lambda **kw:kw,In=lambda x:x)
ce=mod("homeassistant.config_entries",ConfigFlow=Flow,OptionsFlowWithReload=Flow)
sel=mod("homeassistant.helpers.selector",SelectSelector=lambda a:a,
        SelectSelectorConfig=lambda **kw:kw,SelectSelectorMode=types.SimpleNamespace(DROPDOWN="dropdown"))
dr=mod("homeassistant.helpers.device_registry")
er=mod("homeassistant.helpers.entity_registry")
he=mod("homeassistant.helpers",selector=sel,device_registry=dr,entity_registry=er)
ha=mod("homeassistant",config_entries=ce,helpers=he)
core=mod("homeassistant.core",callback=lambda f:f)
stub_modules={v.__name__:v for v in (vol,ce,sel,dr,er,he,ha,core)}
pkg.DOMAIN="localthings_energy"
with patch.dict(sys.modules,stub_modules):
    flowmod=importlib.import_module("candidate.config_flow")

def candidate(id_="one", name="TV", sources=("push","direct"), owner="upstream"):
    return sd.Candidate(id_,name,owner,sources,"active_ready" if sources else "waiting_session")

class FlowTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.f=flowmod.EnergyFlow()
        self.up=[object()]
        self.f.hass=types.SimpleNamespace(config_entries=types.SimpleNamespace(async_entries=lambda _:self.up))
        self.rows=[(candidate(),False)]
        m=patch.object(flowmod,"_inventory",new=AsyncMock(side_effect=lambda _:self.rows))
        m.start()
        self.addCleanup(m.stop)

    async def test_missing_dependency(self):
        self.up=[]
        self.assertEqual((await self.f.async_step_user())["reason"],"localthings_required")

    async def test_single_candidate_auto_selected_not_created(self):
        r=await self.f.async_step_user()
        self.assertEqual((r["type"],r["step_id"],self.f.uid),("form","source","one"))

    async def test_two_candidates_filter_existing_and_select(self):
        self.rows=[(candidate("1","TV"),True),(candidate("2","TV"),False),(candidate("3","TV"),False)]
        r=await self.f.async_step_user()
        self.assertEqual(r["step_id"],"user")
        opts=r["data_schema"]["device"]["options"]
        self.assertEqual({o["value"] for o in opts},{"2","3"})
        r=await self.f.async_step_user({"device":"3"})
        self.assertEqual((r["step_id"],self.f.uid),("source","3"))

    async def test_already_configured_safe_abort(self):
        self.rows=[(candidate(),True)]
        self.assertEqual((await self.f.async_step_user())["reason"],"all_configured")

    async def test_unavailable_source_safe_abort(self):
        self.rows=[(candidate(sources=()),False)]
        self.assertEqual((await self.f.async_step_user())["reason"],"waiting_session")

    async def test_injected_invalid_device_not_created(self):
        self.rows=[(candidate("1"),False),(candidate("2"),False)]
        r=await self.f.async_step_user({"device":"foreign"})
        self.assertEqual(r["errors"],{"device":"device_changed"})

    async def test_unlisted_source_is_rejected(self):
        await self.f.async_step_user()
        r=await self.f.async_step_source({"source":"bridge","experimental":True})
        self.assertEqual(r["errors"],{"source":"source_changed"})

    async def test_explicit_push_consent_and_defaults(self):
        await self.f.async_step_user()
        r=await self.f.async_step_source({"source":"push","experimental":True})
        self.assertEqual(r["step_id"],"consent")
        r=await self.f.async_step_consent({"accept":False})
        self.assertEqual(r["errors"],{"accept":"consent_required"})
        r=await self.f.async_step_consent({"accept":True})
        self.assertEqual(r["type"],"create_entry")
        d=r["data"]
        self.assertEqual((d["device"],d["source"],d["direct"],d["push"],d["experimental"],d["cadence"]),
                         ("one","push",True,True,True,0))
        self.assertEqual((d["rate"],d["confirmed"],d["import_legacy"]),(-1,False,False))

    async def test_bridge_no_active_consent_and_no_active_access(self):
        self.rows=[(candidate(sources=("bridge",)),False)]
        await self.f.async_step_user()
        r=await self.f.async_step_source({"source":"bridge","experimental":False})
        self.assertEqual((r["type"],r["data"]["direct"],r["data"]["push"]),("create_entry",False,False))

    async def test_direct_consent(self):
        await self.f.async_step_user()
        r=await self.f.async_step_source({"source":"direct"})
        self.assertEqual(r["step_id"],"consent")
        r=await self.f.async_step_consent({"accept":True})
        self.assertEqual((r["data"]["direct"],r["data"]["push"]),(True,False))

    async def test_device_added_elsewhere_while_form_open(self):
        await self.f.async_step_user()
        self.rows=[(candidate(),True)]
        r=await self.f.async_step_source({"source":"push"})
        self.assertEqual(r["reason"],"device_changed")

    async def test_device_owner_changes_while_form_open(self):
        await self.f.async_step_user()
        self.rows=[(candidate(owner="different"),False)]
        self.assertEqual((await self.f.async_step_source({"source":"push"}))["reason"],"device_changed")

    async def test_active_source_disappears_before_consent(self):
        await self.f.async_step_user()
        await self.f.async_step_source({"source":"push"})
        self.rows=[(candidate(sources=("direct",)),False)]
        r=await self.f.async_step_consent({"accept":True})
        self.assertEqual(r["reason"],"device_changed")

    async def test_legacy_settings_unchanged_source_can_be_saved_offline(self):
        options=flowmod.Settings()
        options.hass=self.f.hass
        options.config_entry=types.SimpleNamespace(data={"device":"one","push":True},options={})
        self.rows=[]
        r=await options.async_step_init({"source":"push","cadence":910,"poll":300,"experimental":True,
                                         "rate":-1,"currency":"EUR","import_legacy":False,"transport_ack":False})
        self.assertEqual(r["type"],"create_entry")
        self.assertNotIn("transport_ack",r["data"])

    async def test_advanced_source_switch_requires_consent(self):
        options=flowmod.Settings()
        options.hass=self.f.hass
        options.config_entry=types.SimpleNamespace(data={"device":"one","source":"bridge"},options={})
        values={"source":"push","cadence":0,"poll":300,"experimental":True,"rate":-1,
                "currency":"EUR","import_legacy":False,"transport_ack":False}
        r=await options.async_step_init(values)
        self.assertEqual(r["errors"],{"transport_ack":"consent_required"})
        r=await options.async_step_init({**values,"transport_ack":True})
        self.assertEqual(r["type"],"create_entry")
