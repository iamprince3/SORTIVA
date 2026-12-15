"""Repeat the software-only stress scenarios at a common 24-hour horizon."""
import json,time
from pathlib import Path
from backend.campus.model import Facility
out=Path('validation/improvement/stress_local.jsonl');out.parent.mkdir(parents=True,exist_ok=True)
with out.open('w',encoding='utf8') as fp:
    for n,qty in [(30,2000),(10,2000),(20,200),(30,200)]:
        t=time.perf_counter();f=Facility(1,n,qty)
        while f.t<86400 and f.stats()['dispatched']<qty:f.step()
        result=dict(f.stats(),wall_s=time.perf_counter()-t);line=json.dumps(result);print(line,flush=True);fp.write(line+'\n');fp.flush()
