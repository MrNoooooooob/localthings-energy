"""Read-only Home Assistant reference acquisition. Run on a machine with Python 3."""
import argparse
import getpass
import json
import math
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path


def epoch(text):
    return int(datetime.fromisoformat(text.replace("Z","+00:00")).timestamp())


def read(base, token, entity):
    url=base+"/api/states/"+urllib.parse.quote(entity,safe="._")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):
            return None
    req=urllib.request.Request(url,headers={"Authorization":"Bearer "+token,
                                             "Accept":"application/json"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=8) as response:
        return json.load(response)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url",required=True)
    p.add_argument("--diagnose",required=True)
    p.add_argument("--energy",required=True,help="LocalThings Energy reported Wh sensor")
    p.add_argument("--meter",required=True,help="Independent cumulative kWh/Wh meter sensor")
    p.add_argument("--meter-model",required=True)
    p.add_argument("--resolution-wh",type=float,required=True)
    p.add_argument("--max-w",type=float,required=True)
    p.add_argument("--hours",type=float,default=3)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--confirm-tv-only",action="store_true",required=True)
    p.add_argument("--allow-http",action="store_true",help="Only on a trusted local LAN; token otherwise sent unencrypted")
    a=p.parse_args()
    base=a.url.rstrip("/")
    u=urllib.parse.urlsplit(base)
    if u.scheme not in ("https","http") or not u.hostname or u.username or u.password or u.query or u.fragment or u.path:
        p.error("use the base Home Assistant URL without path, credentials or query")
    if u.scheme=="http" and not a.allow_http:
        p.error("HTTPS required unless you explicitly accept local LAN HTTP")
    if not 0<a.hours<=72 or not 0<a.resolution_wh<=10 or not 0<a.max_w<=3000:
        p.error("invalid duration/reference bounds")
    if a.out.exists():
        p.error("output already exists")
    token=getpass.getpass("Home Assistant access token (not saved): ")
    if not token:
        p.error("access token required")
    data={"reference":{"independent":True,"tv_only":True,"meter_model":a.meter_model,
                       "resolution_wh":a.resolution_wh,"maximum_power_w":a.max_w},
          "tv_samples":[],"reference_samples":[]}
    seen=set()
    end=time.monotonic()+a.hours*3600
    try:
        while time.monotonic()<end:
            start=time.monotonic()
            try:
                # Read dedicated, cumulative meter; no service calls or state writes.
                meter=read(base,token,a.meter)
                meter_time=int(time.time())
                unit=meter["attributes"].get("unit_of_measurement")
                factor={"kWh":1000,"Wh":1}.get(unit)
                if factor is None: raise ValueError("meter unit must be kWh or Wh")
                if "last_reported" not in meter: raise ValueError("meter last_reported unavailable")
                val=float(meter["state"])*factor
                if val<0 or not math.isfinite(val): raise ValueError("invalid meter value")
                data["reference_samples"].append({"observed_unix":meter_time,
                    "reported_unix":epoch(meter["last_reported"]),"counter_wh":val})
                da=read(base,token,a.diagnose)
                wh=read(base,token,a.energy)
                db=read(base,token,a.diagnose)
                x,y=da["attributes"],db["attributes"]
                keys=("last_measurement_unix","last_receipt_unix","accepted_since_start","read_status","rejected","duplicates","dropped")
                if all(x.get(k)==y.get(k) for k in keys) and y.get("read_status") in ("accepted","duplicate") and wh["attributes"].get("unit_of_measurement")=="Wh":
                    m=y["last_measurement_unix"]; r=y["last_receipt_unix"]
                    energy = float(wh["state"])
                    if (m not in seen and type(m) is int and type(r) is int
                        and data["reference_samples"][0]["observed_unix"]<=m<=r<=int(time.time())
                        and math.isfinite(energy) and energy>=0):
                        # Conservative: any stream rejection or loss in the covered run
                        # makes physical comparison inconclusive rather than silently dropping data.
                        conflict=bool(y.get("rejected") or y.get("dropped"))
                        data["tv_samples"].append({"measured_unix":m,"received_unix":r,
                            "energy_wh":wh["state"],"conflicted":conflict})
                        seen.add(m)
                        print("Captured TV sample",m,"reference rows",len(data["reference_samples"]),flush=True)
            except Exception:
                # Do not log request URLs or access tokens. Missing samples invalidate coverage.
                print("Read/measurement unavailable; gap retained",flush=True)
            # Checkpoint atomically; private path, no credentials.
            tmp=a.out.with_suffix(a.out.suffix+".tmp")
            fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
            with os.fdopen(fd,"w") as f: json.dump(data,f,indent=2,allow_nan=False)
            os.replace(tmp,a.out)
            time.sleep(max(0,10-(time.monotonic()-start)))
    except KeyboardInterrupt:
        print("Stopped; completed snapshots retained.")
    finally:
        token=None
    print("Capture complete; run validate_reference.py on the file.")


if __name__=="__main__":
    main()
