"""Offline screening of TV interval data against an independent energy meter.

The result is evidence for one setup, not certification or a global release gate.
All times are UTC Unix seconds. Reference counter is cumulative Wh.
"""
import argparse
import bisect
import json
import math
from pathlib import Path


def finite(value):
    if isinstance(value, bool):
        raise ValueError("boolean is not a number")
    v = float(value)
    if not math.isfinite(v) or v < 0:
        raise ValueError("invalid numeric value")
    return v


def timestamp(value):
    if type(value) is not int or not 1_600_000_000 <= value <= 4_102_444_800:
        raise ValueError("invalid Unix timestamp")
    return value


def compare(data):
    identity = data["reference"]
    if identity.get("independent") is not True or identity.get("tv_only") is not True:
        raise ValueError("independent meter and exclusive TV load must be confirmed")
    if not isinstance(identity.get("meter_model"), str) or not identity["meter_model"].strip():
        raise ValueError("meter model required")
    resolution = finite(identity["resolution_wh"])
    max_w = finite(identity["maximum_power_w"])
    if not 0 < resolution <= 10 or not 0 < max_w <= 3000:
        raise ValueError("invalid reference bounds")
    tv = data["tv_samples"]
    meter = data["reference_samples"]
    if len(tv) < 8 or len(meter) < 2:
        return {"result": "INCONCLUSIVE", "reason": "need at least six comparable interior windows"}
    t = [timestamp(x["measured_unix"]) for x in tv]
    r = [timestamp(x["observed_unix"]) for x in meter]
    e = [finite(x["counter_wh"]) for x in meter]
    for i, x in enumerate(tv):
        received = timestamp(x["received_unix"])
        if received < t[i] or x.get("conflicted") is not False:
            raise ValueError("conflicted or invalid TV sample")
    if any(b <= a for a, b in zip(t, t[1:])) or any(b <= a for a, b in zip(r, r[1:])):
        raise ValueError("duplicate or non-monotonic timestamps")
    if any(b < a for a, b in zip(e, e[1:])):
        raise ValueError("reference counter reset; split the measurement")
    gaps = [b-a for a,b in zip(t, t[1:])]
    cadence = sorted(gaps)[len(gaps)//2]
    if not 60 <= cadence <= 1800 or any(abs(g-cadence)>5 for g in gaps):
        return {"result":"INCONCLUSIVE","reason":"non-contiguous or irregular TV windows"}

    def nearest(when):
        ix = bisect.bisect_left(r, when)
        candidates = [i for i in (ix-1, ix) if 0 <= i < len(r)]
        if not candidates:
            raise ValueError("reference endpoint missing")
        i = min(candidates, key=lambda a: abs(r[a]-when))
        sample = meter[i]
        reported = timestamp(sample["reported_unix"])
        if reported > r[i] or r[i] - reported > 30 or abs(r[i]-when)>10:
            raise ValueError("stale or misaligned reference endpoint")
        return i

    def window(start,end,wh):
        a,b = nearest(start),nearest(end)
        if b <= a or any(r[i+1]-r[i]>30 for i in range(a,b)):
            raise ValueError("reference coverage gap")
        if any(timestamp(meter[i]["reported_unix"]) > r[i] or r[i]-meter[i]["reported_unix"]>30 for i in range(a,b+1)):
            raise ValueError("stale reference samples")
        ref=e[b]-e[a]
        # Conservative endpoint/reporting uncertainty; not a calibrated meter certificate.
        timing=(abs(r[a]-start)+abs(r[b]-end)+(r[a]-meter[a]["reported_unix"])+(r[b]-meter[b]["reported_unix"]))
        uncertainty=2*resolution + max_w*timing/3600
        # Reject under-resolved windows from discrimination. Low load is aggregated separately.
        tolerance=max(0.10*ref, uncertainty)
        if ref > max_w*(end-start)/3600 + uncertainty:
            raise ValueError("reference increment exceeds stated meter bound")
        return {"start":start,"end":end,"tv_wh":wh,"reference_wh":ref,"error_wh":wh-ref,
                "reference_avg_w":ref*3600/(end-start),"uncertainty_wh":uncertainty,
                "tolerance_wh":tolerance,"within_tolerance":abs(wh-ref)<=tolerance,
                "resolved":ref > max(5*resolution, 2*uncertainty)}

    hypotheses={"timestamp_is_end":[],"timestamp_is_start":[]}
    try:
        # Exactly the same reported TV records for both timestamp hypotheses.
        for i in range(1,len(tv)-1):
            wh=finite(tv[i]["energy_wh"])
            if wh==65278 or wh>100000:
                raise ValueError("invalid energy/sentinel")
            hypotheses["timestamp_is_end"].append(window(t[i-1],t[i],wh))
            hypotheses["timestamp_is_start"].append(window(t[i],t[i+1],wh))
    except ValueError as exc:
        return {"result":"INCONCLUSIVE","reason":str(exc)}
    summary={}
    for name,rows in hypotheses.items():
        resolved=[x for x in rows if x["resolved"]]
        variation=max(x["reference_wh"] for x in rows)-min(x["reference_wh"] for x in rows)
        total_ref=sum(x["reference_wh"] for x in rows)
        total_tv=sum(x["tv_wh"] for x in rows)
        # Discrimination requires load variation, several resolved windows and consistent
        # individual and aggregate agreement; a steady load is not enough.
        enough=len(resolved)>=3 and variation>=max(5,5*resolution) and total_ref>=10*resolution
        passed=enough and all(x["within_tolerance"] for x in rows) and abs(total_tv-total_ref)<=max(.10*total_ref,sum(x["uncertainty_wh"] for x in rows))
        summary[name]={"passes":passed,"adequate":enough,"resolved_windows":len(resolved),
            "failed_windows":sum(not x["within_tolerance"] for x in rows),
            "reference_wh":total_ref,"tv_wh":total_tv,"bias_wh":total_tv-total_ref,
            "mean_absolute_error_wh":sum(abs(x["error_wh"]) for x in rows)/len(rows),
            "reference_variation_wh":variation,"windows":rows}
    winners=[name for name,x in summary.items() if x["passes"]]
    result="INCONCLUSIVE"
    reason="both timestamp interpretations fit, or reference resolution/variation insufficient"
    if len(winners)==1:
        other=next(name for name in summary if name!=winners[0])
        if summary[other]["adequate"] and summary[other]["failed_windows"]>=2:
            result="REFERENCE_COMPARISON_PASS"
            reason="one timestamp interpretation fits; other has at least two failing windows"
    if not winners and all(x["adequate"] for x in summary.values()) and all(x["failed_windows"] for x in summary.values()):
        result="REFERENCE_COMPARISON_FAIL"
        reason="neither timestamp interpretation fits the reference"
    return {"result":result,"reason":reason,"matched_hypothesis":winners[0] if result=="REFERENCE_COMPARISON_PASS" else None,
            "cadence_seconds":cadence,"comparison_windows":len(tv)-2,"hypotheses":summary,
            "standby_certified":False,"production_enabled":False,
            "notes":["Engineering screening only; independently documented meter accuracy required.",
                     "Low-power/standby needs a separate extended aggregate test above counter resolution.",
                     "No automatic activation of confirmed energy statistics."]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    try:
        result=compare(json.loads(args.input.read_text()))
    except (ValueError,TypeError,KeyError,OverflowError) as exc:
        result={"result":"INVALID","reason":str(exc)}
    text=json.dumps(result,indent=2,allow_nan=False)+"\n"
    if args.output:
        args.output.write_text(text)
    print(text,end="")
    return 0 if result["result"]=="REFERENCE_COMPARISON_PASS" else 2


if __name__=="__main__":
    raise SystemExit(main())
