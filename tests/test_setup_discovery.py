"""Pure device/transport eligibility tests: no Home Assistant or network."""
import importlib
import unittest
from enum import Enum
from types import SimpleNamespace as NS
from test_release import pkg

sd = importlib.import_module("candidate.setup_discovery")
HREF=sd.HREF

def entry(id_="upstream", state="loaded", **kw):
    return NS(entry_id=id_, state=state, **kw)

def device(id_="tv1", owner="upstream", name="Living room", **kw):
    d=dict(id=id_, config_entry_id=owner, name_by_user=name, name="TV", model="Example",
           disabled_by=None)
    d.update(kw)
    return NS(**d)

def entity(id_="tv1", cls="tv", platform="localthings", owner="upstream",
           name="media_player.tv", uid="unique", disabled=None):
    return NS(device_id=id_, platform=platform, config_entry_id=owner,
              entity_id=name, original_device_class=cls, device_class=None,
              unique_id=uid, disabled_by=disabled)

def forbidden(*args, **kwargs):
    raise AssertionError("Discovery must not perform active operations")

def coordinator(*, advertised=True, observing=True, **kw):
    c=dict(has_href=lambda href: advertised and href==HREF,
           _session=NS(supports_observe=observing,subscribe=forbidden,unsubscribe=forbidden),
           _session_lock=object(),_retire_debug_relation=forbidden,
           _observe=NS(reserve_tap=forbidden,release_tap=forbidden,start_tap=forbidden,
                       coordinator_observes=forbidden,_notify_cond=object()))
    c.update(kw)
    return NS(**c)

def bridge(id_="tv1", disabled=None):
    return [entity(id_,None,name=f"sensor.{i}",uid=f"id_tv_energy_{key}",disabled=disabled)
            for i,key in enumerate(("energy_wh","measurement_time","received_time"))]

class DiscoveryTests(unittest.TestCase):
    def inspect(self, d=None, es=None, upstream=None, c=None, version="0.45.0", read=True, state=None):
        d=d or device()
        return sd.inspect_device(d, [entity(d.id)] if es is None else es,
             [entry()] if upstream is None else upstream,
             {"upstream":coordinator() if c is None else c},version,read,
             lambda _: state)

    def test_push_recommended_and_direct_optional(self):
        r=self.inspect()
        self.assertEqual(r.sources,("push","direct"))
        self.assertEqual(r.recommended,"push")

    def test_calendar_version_exact_support(self):
        for version in ("0.44.0", "0.45.0", "2027.1.0"):
            self.assertEqual(self.inspect(version=version).sources, ("push", "direct"))
        for version in ("2027.1.1", "2027.2.0", "2027.1.0-alpha.1"):
            self.assertEqual(self.inspect(version=version, c=NS(has_href=forbidden)).status,
                             "unsupported_version")

    def test_passive_bridge_takes_precedence_even_unknown_version(self):
        self.assertEqual(self.inspect(es=[entity()]+bridge(),version="9.0.0").sources,("bridge",))

    def test_no_bridge_when_disabled(self):
        self.assertEqual(self.inspect(es=[entity()]+bridge(disabled="user")).recommended,"push")

    def test_non_tv_ignored_even_with_energy_sensors(self):
        self.assertIsNone(self.inspect(es=[entity(cls="speaker")]+bridge()))

    def test_other_platform_is_not_upstream(self):
        self.assertIsNone(self.inspect(es=[entity(platform="samsungtv")]))

    def test_unrelated_device_ignored(self):
        self.assertIsNone(self.inspect(es=[entity(id_="another")]))

    def test_unrelated_config_entry_ignored(self):
        self.assertIsNone(self.inspect(es=[entity(owner="other")]))

    def test_registry_live_tv_class_supported(self):
        self.assertEqual(self.inspect(es=[entity(cls=None)],state=NS(attributes={"device_class":"tv"})).recommended,"push")

    def test_disabled_tv_ignored(self):
        self.assertIsNone(self.inspect(es=[entity(disabled="user")]))

    def test_disabled_device_ignored(self):
        self.assertIsNone(self.inspect(d=device(disabled_by="user")))

    def test_legacy_registry_owner(self):
        d=device(owner=None, config_entries={"upstream","unrelated"})
        self.assertEqual(self.inspect(d=d).source_entry_id,"upstream")

    def test_ambiguous_legacy_owner_ignored(self):
        d=device(owner=None, config_entries={"upstream","other"})
        self.assertIsNone(self.inspect(d=d,upstream=[entry(),entry("other")]))

    def test_unknown_version_never_inspects_coordinator(self):
        r=self.inspect(c=NS(has_href=forbidden),version="9.0.0")
        self.assertEqual((r.sources,r.status),((),"unsupported_version"))

    def test_real_config_entry_state_enum(self):
        class ConfigEntryState(Enum):
            LOADED = "loaded"
            SETUP_RETRY = "setup_retry"
        self.assertEqual(self.inspect(upstream=[entry(state=ConfigEntryState.LOADED)]).recommended, "push")
        self.assertEqual(self.inspect(upstream=[entry(state=ConfigEntryState.SETUP_RETRY)]).status, "waiting_localthings")

    def test_source_not_loaded(self):
        r=self.inspect(upstream=[entry(state="setup_retry")])
        self.assertEqual(r.status,"waiting_localthings")

    def test_no_session(self):
        self.assertEqual(self.inspect(c=coordinator(_session=None)).status,"waiting_session")

    def test_missing_resource_never_active(self):
        self.assertEqual(self.inspect(c=coordinator(advertised=False)).status,"energy_resource_missing")

    def test_upstream_energy_handler_never_competes(self):
        self.assertEqual(self.inspect(c=coordinator(tv_energy=object())).status,"bridge_sensors_missing")

    def test_direct_only_when_push_unavailable(self):
        self.assertEqual(self.inspect(c=coordinator(observing=False)).sources,("direct",))

    def test_no_service_no_observe(self):
        self.assertEqual(self.inspect(c=coordinator(observing=False),read=False).sources,())

    def test_push_allowed_without_direct_service(self):
        self.assertEqual(self.inspect(read=False).sources,("push",))

    def test_incomplete_adapter_fail_closed(self):
        self.assertEqual(self.inspect(c=NS()).status,"unsupported_api")

    def test_unexpected_upstream_container_fail_closed(self):
        r=sd.inspect_device(device(),[entity()],[entry()],None,"0.45.0",True,lambda _:None)
        self.assertEqual(r.status,"unsupported_api")

    def test_upstream_exception_fail_closed(self):
        self.assertEqual(self.inspect(c=NS(has_href=lambda _: 1/0)).status,"unsupported_api")

    def test_duplicate_rows_bridge_does_not_match(self):
        self.assertEqual(self.inspect(es=[entity()]+bridge()+bridge()).recommended,"push")

    def test_existing_entries_are_excluded_by_both_keys(self):
        es=[NS(unique_id="tv1",data={"device":"tv2"}),NS(unique_id="tv3",data={})]
        self.assertEqual(sd.configured_devices(es),{"tv1","tv2","tv3"})

    def test_inventory_mixed_devices_and_preserves_old_entry(self):
        ds=[device("tv1"),device("tv2",name="Bedroom"),device("speaker")]
        entities={"tv1":[entity("tv1")],"tv2":[entity("tv2")],"speaker":[entity("speaker",cls="speaker")]}
        rows=sd.inventory(ds,entities.__getitem__,[entry()],[NS(unique_id="tv1",data={"device":"tv1"})],
                          {"upstream":coordinator()},"0.45.0",True,lambda _:None)
        self.assertEqual([(c.device_id,registered) for c,registered in rows],[("tv2",False),("tv1",True)])

    def test_inventory_does_not_inspect_unrelated_config_entries(self):
        ds=[device("tv1"),device("unrelated",owner="other")]
        seen=[]
        def lookup(id_):
            seen.append(id_)
            return [entity(id_)]
        rows=sd.inventory(ds,lookup,[entry()],[],{"upstream":coordinator()},
                          "0.45.0",True,lambda _:None)
        self.assertEqual(seen,["tv1"])
        self.assertEqual(len(rows),1)

    def test_name_collisions_do_not_hide_devices(self):
        cs=[sd.Candidate(str(i),n,"upstream",("bridge",),"bridge_ready") for i,n in enumerate(("TV","TV (2)","TV","TV"))]
        self.assertEqual(len(set(sd.labels(cs).values())),4)

    def test_abort_reasons(self):
        c=sd.Candidate("x","TV","u",(),"waiting_session")
        self.assertEqual(sd.abort_reason([]),"no_compatible_tv")
        self.assertEqual(sd.abort_reason([(c,True)]),"all_configured")
        self.assertEqual(sd.abort_reason([(c,False)]),"waiting_session")
