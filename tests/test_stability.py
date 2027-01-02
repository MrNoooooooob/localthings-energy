"""Regression cases for transient session loss and historical-only diagnostics."""
import importlib
import tempfile
import time
import types
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock, patch

from test_release import runtime, stream, T
from test_setup_flow import flowmod, stub_modules, mod, ha, dr, er
from test_setup_discovery import device, entry, entity, coordinator, forbidden

P=stream.PREFIX
NS=types.SimpleNamespace


def energy(t, wh="25.5369"):
    return {P+"cumulativePower":wh,P+"cumulativeUnit":"Wh",P+"cumulativeDateUTC":t}


def native(w="42"):
    return {P+"instantaneousPower":w,P+"instantaneousPowerUnit":"W"}


class Stability(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.clock=T-10
        p=patch.object(runtime.time,"time",side_effect=lambda:self.clock)
        p.start()
        self.addCleanup(p.stop)
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        async def run(fn,*args):
            return fn(*args)
        hass=NS(config=NS(time_zone="UTC"),async_add_executor_job=run)
        config=NS(data={"device":"synthetic","experimental":True,"source":"push"},options={})
        self.rt=runtime.Runtime(hass,config,"0.45.0","synthetic",Path(self.tmp.name)/"test.sqlite3")
        self.rt.direct_mode=lambda now:None
        self.rt.push=NS(bound=object(),status="receiving",drain=AsyncMock(),dropped=0,
                        attach_count=1,subscribe_failures=0)
        await self.rt.start()

    async def update(self,*reps,new_session=False,status="receiving"):
        async def drain():
            if new_session:
                self.rt.push.bound=object()
                self.rt.push.attach_count+=1
                self.rt.push.status="subscribed"
            else:
                self.rt.push.status=status
            return [(time.monotonic(),rep) for rep in reps]
        self.rt.push.drain.side_effect=drain
        await self.rt.update()

    async def seed(self):
        await self.update(energy(T-910,"1"))
        self.clock=T+900
        await self.update(energy(T))
        self.assertAlmostEqual(float(self.rt.power()),101.0250989011,places=7)
        self.assertEqual(self.rt.stream.accepted,2)

    def history(self):
        return self.rt.last_valid_power

    async def test_rebind_historical_only_and_recovery(self):
        await self.seed()
        old=self.history().copy()
        totals=self.rt.totals.copy()
        self.clock+=210
        await self.update({},new_session=True)
        self.assertIsNone(self.rt.power())
        self.assertEqual(self.rt.reader.status,"no_energy_fields")
        self.assertEqual(self.history(),old)
        self.assertEqual(self.rt.totals,totals)
        self.assertEqual(self.rt.reader.empty_messages,1)
        self.assertEqual(self.rt.reader.last_empty_received,self.clock)
        self.clock=T+1810
        await self.update(energy(T+910,"22"))
        self.assertIsNotNone(self.rt.power())
        self.assertEqual(self.history()["measurement_unix"],T+910)
        self.assertEqual(self.rt.stream.accepted,3)
        self.assertEqual(self.rt.totals["total"][2],3)

    async def test_empty_same_session_retains_fresh_original_timestamps(self):
        await self.seed()
        old=self.history().copy()
        self.clock+=240
        await self.update({},{"rt":[P+"energyconsumption"]})
        self.assertEqual(self.history(),old)
        self.assertIsNotNone(self.rt.power())
        self.assertEqual(self.rt.stream.last.received,T+900)
        self.assertEqual(self.rt.reader.empty_messages,2)
        self.assertEqual(self.rt.stream.accepted,2)
        self.assertEqual(self.rt.reader.status,"accepted")

    async def test_metadata_does_not_extend_expiry(self):
        await self.seed()
        old=self.history().copy()
        self.clock+=1201
        await self.update({})
        self.assertIsNone(self.rt.power())
        self.assertEqual(self.history(),old)
        self.assertTrue(self.history()["historical_only"])

    async def test_native_preserves_true_zero_and_provenance(self):
        self.clock=T+900
        await self.update(native("0"))
        self.assertEqual(self.rt.power(),Decimal(0))
        old=self.history().copy()
        self.assertEqual(old["source"],"native")
        self.assertEqual(old["value_w"],0)
        self.assertIsNone(old["measurement_unix"])
        self.assertEqual(old["receipt_unix"],self.clock)
        self.clock+=60
        await self.update({})
        self.assertEqual(self.history(),old)
        self.assertEqual(self.rt.power(),Decimal(0))
        await self.update({},new_session=True)
        self.assertIsNone(self.rt.power())
        self.assertEqual(self.history(),old)

    async def test_conflict_retires_corresponding_historical_interval(self):
        await self.seed()
        self.clock+=60
        await self.update(energy(T,"33"))
        self.assertIsNone(self.rt.power())
        self.assertIsNone(self.history())
        self.assertTrue(self.rt.stream.conflict)
        self.assertEqual(self.rt.totals["total"][2],1)

    async def test_conflict_then_new_measurement_same_drain_retires_old_history(self):
        await self.seed()
        self.clock=T+1810
        await self.update(energy(T,"33"),energy(T+910,"22"))
        self.assertFalse(self.rt.stream.conflict)
        self.assertIsNone(self.rt.power())  # gap after conflicted interval
        self.assertIsNone(self.history())
        self.assertEqual(self.rt.totals["total"][2],2)

    async def test_wrong_resource_does_not_count_as_heartbeat(self):
        await self.seed()
        old=self.history().copy()
        await self.update({"rt":["wrong"]})
        self.assertIsNone(self.rt.power())
        self.assertEqual(self.rt.reader.status,"wrong_resource")
        self.assertEqual(self.rt.reader.empty_messages,0)
        self.assertEqual(self.history(),old)

    async def test_duplicates_do_not_renew_or_add_journal(self):
        await self.seed()
        old=self.history().copy()
        self.clock+=150
        await self.update(energy(T))
        self.assertEqual(self.history(),old)
        self.assertEqual(self.rt.stream.duplicates,1)
        self.assertEqual(self.rt.totals["total"][2],2)

    async def test_queue_overflow_fails_closed(self):
        await self.seed()
        old=self.history().copy()
        await self.update(status="queue_overflow")
        self.assertIsNone(self.rt.power())
        self.assertEqual(self.history(),old)

    async def test_first_empty_does_not_create_power_or_energy(self):
        await self.update({}, {})
        self.assertIsNone(self.rt.power())
        self.assertIsNone(self.history())
        self.assertEqual(self.rt.stream.accepted,0)
        self.assertEqual(self.rt.reader.empty_messages,2)

    async def test_restart_does_not_restore_history_as_live(self):
        await self.seed()
        rt=runtime.Runtime(self.rt.hass,NS(data=self.rt.cfg,options={}),"0.45.0",
                           "synthetic",self.rt.journal.path)
        await rt.start()
        self.assertIsNone(rt.power())
        self.assertIsNone(rt.last_valid_power)
        self.assertEqual(rt.totals["total"][2],2)

    async def test_native_and_interval_no_impersonation(self):
        await self.seed()
        self.assertIsNone(self.rt.reader.native)
        self.assertEqual(self.history()["source"],"experimental_energy_interval")
        self.assertTrue(self.history()["estimated"])
        self.assertEqual(self.history()["receipt_unix"],T+900)
        self.assertEqual(self.history()["measurement_unix"],T)

    async def test_direct_metadata_no_failure_backoff(self):
        r=self.rt.reader
        r.hass=NS(services=NS(has_service=lambda *_:True,async_call=AsyncMock(
            return_value={"href":stream.HREF,"code":"2.05","rep":{}})))
        r.failures=2
        await r.refresh()
        self.assertEqual(r.failures,0)
        self.assertEqual(r.status,"no_energy_fields")
        self.assertGreater(r.next_read-time.monotonic(),299)
        self.assertLessEqual(r.next_read-time.monotonic(),300)
        self.assertIsNone(r.snapshot())

class RegistryAPI(unittest.IsolatedAsyncioTestCase):
    async def test_scoped_lookup_without_mapping_and_no_duplicate(self):
        up=[entry(),entry("other")]
        tv=device("tv1")
        ambiguous=device("shared",owner=None,config_entries={"upstream","other"})
        reg=NS(devices=NS(values=forbidden))
        calls=[]
        def lookup(registry, id_):
            self.assertIs(registry,reg)
            calls.append(id_)
            return [tv,tv,ambiguous] if id_=="upstream" else [ambiguous]
        hass=NS(config_entries=NS(async_entries=lambda d:up if d=="localthings" else []),
                data={"localthings":{"upstream":coordinator(),"other":coordinator()}},
                states=NS(get=lambda _:None),services=NS(has_service=lambda *_:True))
        loader=mod("homeassistant.loader",async_get_custom_components=AsyncMock(
            return_value={"localthings":NS(version="0.45.0")}))
        with patch.dict("sys.modules",{**stub_modules,loader.__name__:loader}), \
             patch.object(ha,"loader",loader,create=True), \
             patch.object(dr,"async_get",lambda h:reg,create=True), \
             patch.object(dr,"async_entries_for_config_entry",lookup,create=True), \
             patch.object(er,"async_get",lambda h:object(),create=True), \
             patch.object(er,"async_entries_for_device",lambda r,id_:[entity(id_)],create=True):
            rows=await flowmod._inventory(hass)
        self.assertEqual(calls,["upstream","other"])
        self.assertEqual([(c.device_id,configured) for c,configured in rows],[("tv1",False)])

class PushCounters(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        import asyncio
        from unittest.mock import Mock
        push=importlib.import_module("candidate.localthings_energy_push")
        self.tap=object()
        self.obs=NS(reserve_tap=Mock(return_value=self.tap),release_tap=Mock(),
                    start_tap=Mock(),coordinator_observes=lambda _:False,_notify_cond=object())
        self.session=NS(supports_observe=True,subscribe=Mock(),unsubscribe=Mock())
        self.coordinator=NS(_session_lock=asyncio.Lock(),_observe=self.obs,_session=self.session,
                            has_href=lambda _:True,_retire_debug_relation=AsyncMock())
        async def run(fn,*args): return fn(*args)
        self.push=push.Push(NS(async_add_executor_job=run),"synthetic","0.45.0")

    async def test_successful_reattach_count(self):
        await self.push.attach(self.coordinator)
        self.assertEqual(self.push.attach_count,1)
        await self.push.close()
        await self.push.attach(self.coordinator)
        self.assertEqual(self.push.attach_count,2)
        self.assertEqual(self.push.subscribe_failures,0)
        await self.push.close()

    async def test_failed_subscribe_counts_and_releases(self):
        self.session.subscribe.side_effect=RuntimeError("synthetic")
        with self.assertRaises(RuntimeError):
            await self.push.attach(self.coordinator)
        self.assertIsNone(self.push.bound)
        self.assertEqual(self.push.subscribe_failures,1)
        self.assertEqual(self.push.attach_count,0)
        self.obs.release_tap.assert_called_once()

    async def test_waiting_session_not_failure(self):
        self.coordinator._session=None
        await self.push.attach(self.coordinator)
        self.assertEqual(self.push.status,"waiting_session")
        self.assertEqual(self.push.subscribe_failures,0)

    async def test_calver_owned_subscription_and_cleanup(self):
        self.push.version = "2027.1.0"
        await self.push.attach(self.coordinator)
        self.assertEqual(self.push.status, "subscribed")
        self.session.subscribe.assert_called_once()
        await self.push.close()
        self.coordinator._retire_debug_relation.assert_awaited_once()
        self.obs.release_tap.assert_called_once()

    async def test_calver_existing_upstream_relation_not_retired(self):
        self.push.version = "2027.1.0"
        self.obs.coordinator_observes = lambda _: True
        await self.push.attach(self.coordinator)
        self.assertEqual(self.push.status, "subscribed")
        self.session.subscribe.assert_not_called()
        await self.push.close()
        self.coordinator._retire_debug_relation.assert_not_called()
        self.obs.release_tap.assert_called_once()

    async def test_future_calver_never_calls_private_adapter(self):
        self.push.version = "2027.1.1"
        await self.push.attach(self.coordinator)
        self.assertEqual(self.push.status, "unsupported_version")
        self.assertIsNone(self.push.bound)
        self.obs.reserve_tap.assert_not_called()
        self.session.subscribe.assert_not_called()

    async def test_calver_session_replaced(self):
        import asyncio
        import threading
        from unittest.mock import Mock
        self.push.version = "2027.1.0"
        self.tap = NS(items=[], dropped=0)
        self.obs.reserve_tap.return_value = self.tap
        self.obs._notify_cond = threading.Condition()
        self.push.hass.data = {"localthings": {"synthetic": self.coordinator}}
        await self.push.drain()
        self.assertEqual(self.push.attach_count, 1)
        old = self.session
        new = NS(supports_observe=True, subscribe=Mock(), unsubscribe=Mock())
        self.coordinator._session = new
        await self.push.drain()
        self.assertEqual(self.push.attach_count, 2)
        new.subscribe.assert_called_once()
        self.coordinator._retire_debug_relation.assert_awaited_once()
        self.assertIs(self.push.bound[1], new)
        await self.push.close()

class RuntimeVersionTests(unittest.IsolatedAsyncioTestCase):
    async def test_unknown_existing_direct_entry_cannot_read(self):
        import asyncio
        with tempfile.TemporaryDirectory() as path:
            async def run(fn, *args):
                return fn(*args)
            hass = NS(config=NS(time_zone="UTC"), async_add_executor_job=run)
            cfg = NS(data={"device":"synthetic", "experimental":True, "source":"direct"}, options={})
            rt = runtime.Runtime(hass, cfg, "2027.1.1", "synthetic", Path(path)/"journal.sqlite3")
            rt.reader.refresh = AsyncMock(side_effect=AssertionError("unexpected read"))
            await rt.start()
            await rt.update()
            self.assertEqual(rt.reader.status, "unsupported_version")
            rt.reader.refresh.assert_not_called()
            self.assertIsNone(rt.power())
