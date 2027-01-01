"""Regression cases for separate channels, interval diagnostics and recovery."""
import importlib
import unittest
from decimal import Decimal
from unittest.mock import patch
from test_release import pkg, power, stream, runtime, T

reader = importlib.import_module("candidate.localthings_energy_reader")
P = stream.PREFIX

class ReaderRegression(unittest.TestCase):
    def setUp(self):
        self.clock=T+900
        mock=patch.object(reader.time,"time",side_effect=lambda:self.clock)
        mock.start()
        self.addCleanup(mock.stop)
        self.r=reader.Reader(None,"synthetic",True)
    def energy(self, t, wh="25"):
        return {P+"cumulativePower":wh,P+"cumulativeUnit":"Wh",P+"cumulativeDateUTC":t}
    def native(self, value="42", unit="W"):
        return {P+"instantaneousPower":value,P+"instantaneousPowerUnit":unit}
    def seed(self):
        self.clock=T-10
        self.r.consume_rep(self.energy(T-910),self.clock)
        self.clock=T+900
        self.r.consume_rep(self.energy(T),self.clock)
        self.assertIsNotNone(self.r.snapshot().experimental_w)
    def test_native_then_energy_preserves_native(self):
        self.r.consume_rep(self.native(),self.clock)
        self.r.consume_rep(self.energy(T),self.clock)
        self.assertEqual(self.r.native,Decimal("42"))
    def test_energy_then_native_preserves_average(self):
        self.seed()
        self.r.consume_rep(self.native("0"),self.clock)
        self.assertEqual(self.r.native,Decimal(0))
        self.assertIsNotNone(self.r.snapshot().experimental_w)
    def test_invalid_native_does_not_destroy_energy(self):
        self.seed()
        self.r.consume_rep(self.native("65278"),self.clock)
        self.assertIsNone(self.r.native)
        self.assertIsNotNone(self.r.snapshot().experimental_w)
    def test_expired_native_not_renewed_by_energy(self):
        self.r.consume_rep(self.native(),self.clock)
        self.clock+=1201
        self.r.consume_rep(self.energy(T+910),self.clock)
        self.assertIsNone(self.r.native)
    def test_conflict_does_not_destroy_independent_native(self):
        self.seed()
        self.r.consume_rep(self.native(),self.clock)
        self.assertEqual(self.r.consume_rep(self.energy(T,"30"),self.clock),"conflict")
        self.assertEqual(self.r.native,Decimal("42"))
        self.assertIsNone(self.r.snapshot())
    def test_partial_energy_keeps_native_but_invalidates_energy(self):
        self.seed()
        self.r.consume_rep(self.native(),self.clock)
        self.assertEqual(self.r.consume_rep({P+"cumulativeUnit":"Wh"},self.clock),"invalid_or_stale")
        self.assertEqual(self.r.native,Decimal("42"))
        self.assertIsNone(self.r.snapshot())
    def test_no_energy_heartbeat_does_not_refresh_native(self):
        self.r.consume_rep(self.native(),self.clock)
        self.clock+=1201
        self.r.consume_rep({},self.clock)
        self.assertIsNone(self.r.native)
    def test_wrong_resource_invalidates_both(self):
        self.seed()
        self.r.consume_rep(self.native(),self.clock)
        self.r.consume_rep({"rt":["wrong"]},self.clock)
        self.assertIsNone(self.r.native)
        self.assertIsNone(self.r.snapshot())
    def test_full_get_does_not_reset_other_channel(self):
        self.seed()
        self.r.consume({"href":stream.HREF,"code":"2.05","rep":self.native()},self.clock)
        self.assertIsNotNone(self.r.snapshot().experimental_w)

class IntervalRegression(unittest.TestCase):
    def test_reported_interval_reflects_gap(self):
        s=stream.Stream(True)
        s.ingest("1","Wh",T,T+900,T+900)
        s.ingest("1","Wh",T+1820,T+2720,T+2720)
        self.assertEqual(s.observed_interval(),1820)
        self.assertEqual(s.cadence(),910)
        self.assertEqual(s.result(T+2720).reason,"implausible_interval")
    def test_auto_learns_900_and_910(self):
        for cadence in (900,910):
            s=stream.Stream(True)
            s.interval=0
            for i in range(4):
                t=T+i*cadence
                s.ingest("2.5","Wh",t,t+900,t+900)
            self.assertEqual(s.cadence(),cadence)
            self.assertEqual(s.observed_interval(),cadence)
            self.assertIsNotNone(s.result(t+900).experimental_w)
    def test_no_interval_without_previous(self):
        self.assertIsNone(stream.Stream().observed_interval())
    def test_display_precision_not_calculation(self):
        raw=Decimal("10.000000879120879")
        self.assertEqual(power.display_power(raw),Decimal("10.00"))
        self.assertIsNone(power.display_power(None))
        self.assertEqual(raw,Decimal("10.000000879120879"))
