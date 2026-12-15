"""Record measured model SOC for three robots in one single-facility run."""
import json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.campus.model import Facility
f=Facility(1,6,40,"NEAREST")
selected=f.robots[:3]
samples={r.id:[] for r in selected}
def sample():
    for r in selected:
        samples[r.id].append([f.t,r.soc])
sample()
while f.t<86400 and f.stats()["dispatched"]<40:
    f.step()
    if f.t%60==0:sample()
if samples[selected[0].id][-1][0]!=f.t:sample()
assert all(0<=s<=100 for vals in samples.values() for _,s in vals)
result={"site":"WH-01","fleet":6,"workload":40,"policy":"NEAREST","sampling_interval_s":60,"dispatched":f.stats()["dispatched"],"simulated_s":f.t,"samples":samples}
path=ROOT/"benchmarks/enhancement/soc_trace.json"
path.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
print(path.name,result["dispatched"],result["simulated_s"])
