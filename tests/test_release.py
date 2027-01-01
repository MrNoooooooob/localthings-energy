import importlib
import sys
import types
import unittest
from decimal import Decimal
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"custom_components"/"localthings_energy"
pkg=types.ModuleType("candidate")
pkg.__path__=[str(P)]
sys.modules["candidate"]=pkg
power=importlib.import_module("candidate.localthings_energy_power")
stream=importlib.import_module("candidate.localthings_energy_stream")
runtime=importlib.import_module("candidate.localthings_energy_runtime")
sys.path.insert(0,str(ROOT/"tools"))
from validate_reference import compare

T=1798730000

class PowerTests(unittest.TestCase):
    def evaluation(self, **kw):
        base=dict(energy_wh="26.239389",measured_ts=T,previous_measured_ts=T-910,
                  received_ts=T+900,now_ts=T+900,experimental_enabled=True)
        base.update(kw)
        return power.evaluate_power(**base)

    def test_exact_fallback(self):
        r=self.evaluation()
        v,source,quality,estimated=power.preferred_power(None,r)
        self.assertAlmostEqual(float(v),103.80417626373625,places=10)
        self.assertEqual((source,quality,estimated),("experimental_energy_interval","unverified_average",True))
        self.assertIsNone(r.native_w)
        self.assertFalse(r.production_enabled)

    def test_zero_native_beats_calculated(self):
        v,source,quality,estimated=power.preferred_power(Decimal(0),self.evaluation())
        self.assertEqual((v,source,estimated),(Decimal(0),"native",False))

    def test_native_missing_falls_back(self):
        self.assertEqual(power.preferred_power(None,self.evaluation())[1],"experimental_energy_interval")

    def test_bad_values_and_staleness(self):
        for params in ({"energy_wh":"65278"},{"now_ts":T+2500},{"previous_measured_ts":T-1820},{"conflicted":True},{"experimental_enabled":False}):
            self.assertIsNone(power.preferred_power(None,self.evaluation(**params))[0])

    def test_zero_energy_is_valid(self):
        self.assertEqual(power.preferred_power(None,self.evaluation(energy_wh="0"))[0],Decimal(0))

    def test_unit_parsing(self):
        self.assertEqual(stream.scaled("0.025","kWh","wh"),Decimal("25"))
        self.assertIsNone(stream.scaled("25",None,"wh"))
        self.assertIsNone(stream.scaled("65278","Wh","wh"))

    def test_duplicate_conflict(self):
        s=stream.Stream(True)
        self.assertEqual(s.ingest("1","Wh",T,T+900,T+900),"accepted")
        self.assertEqual(s.ingest("1","Wh",T,T+900,T+900),"duplicate")
        self.assertEqual(s.ingest("2","Wh",T,T+900,T+900),"conflict")
        self.assertIsNone(s.result(T+900).experimental_w)

    def test_confirmed_checkbox_cannot_mark_sample(self):
        rt=runtime.Runtime.__new__(runtime.Runtime)
        rt.cfg={"confirmed":True}
        rt.stream=types.SimpleNamespace(previous=stream.Sample(Decimal("1"),T-910,T-10),cadence=lambda:910)
        rt.history=[]
        rt.pending=[]
        rt.record(stream.Sample(Decimal("2"),T,T+900),False)
        self.assertIs(rt.pending[0][3],False)

def fixture(energy_by_interval,interpretation):
    cadence=900
    ts=[T+i*cadence for i in range(len(energy_by_interval)+1)]
    reference=[]
    total=1000.0
    for i,wh in enumerate(energy_by_interval):
        for k in range(0,cadence,10):
            reference.append({"observed_unix":ts[i]+k,"reported_unix":ts[i]+k,
                              "counter_wh":round(total+wh*k/cadence,5)})
        total+=wh
    reference.append({"observed_unix":ts[-1],"reported_unix":ts[-1],"counter_wh":total})
    tv=[]
    for i,t in enumerate(ts):
        index=max(0,min(i-(interpretation=="end"),len(energy_by_interval)-1))
        tv.append({"measured_unix":t,"received_unix":t+900,"energy_wh":energy_by_interval[index],"conflicted":False})
    return {"reference":{"meter_model":"synthetic reference fixture","tv_only":True,"independent":True,"resolution_wh":0.1,"maximum_power_w":500},
            "reference_samples":reference,"tv_samples":tv}

class ReferenceTests(unittest.TestCase):
    def test_end_hypothesis(self):
        d=fixture([20,1,25,2,35,3,28,5],"end")
        result=compare(d)
        self.assertEqual(result["result"],"REFERENCE_COMPARISON_PASS")
        self.assertEqual(result["matched_hypothesis"],"timestamp_is_end")
        self.assertFalse(result["production_enabled"])

    def test_start_hypothesis(self):
        result=compare(fixture([20,1,25,2,35,3,28,5],"start"))
        self.assertEqual(result["matched_hypothesis"],"timestamp_is_start")

    def test_constant_load_unresolved(self):
        self.assertEqual(compare(fixture([25]*8,"end"))["result"],"INCONCLUSIVE")

    def test_incorrect_values_fail(self):
        d=fixture([20,1,25,2,35,3,28,5],"end")
        for t in d["tv_samples"]: t["energy_wh"]=80
        self.assertEqual(compare(d)["result"],"REFERENCE_COMPARISON_FAIL")

    def test_gaps_inconclusive(self):
        d=fixture([20,1,25,2,35,3,28,5],"end")
        del d["reference_samples"][2:15]
        self.assertEqual(compare(d)["result"],"INCONCLUSIVE")

    def test_unconfirmed_wiring_rejected(self):
        d=fixture([20,1,25,2,35,3,28,5],"end")
        d["reference"]["tv_only"]=False
        with self.assertRaises(ValueError): compare(d)


if __name__=="__main__":
    unittest.main()
