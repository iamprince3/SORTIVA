"""Paired, reproducible simulation experiments. No external PLC connection."""
import csv
import json
from pathlib import Path
from time import perf_counter
from backend.simulation.engine import FleetSimulation
from backend.simulation.strategies import FIFOComparison, ReservedFleet

STRATEGIES = {'S01_FIFO': FIFOComparison, 'S02_M10': FleetSimulation, 'S03_RESERVATION': ReservedFleet}
SCENARIOS = [('nominal_6',6,100),('nominal_12',12,100),('nominal_18',18,100),('low_soc_12',12,25)]

def experiment(name, count, soc, strategy, max_ticks=600):
    sim = STRATEGIES[strategy](job_count=count)
    sim.robots[0].soc = soc
    max_stall = 0
    start = perf_counter()
    for _ in range(max_ticks):
        sim.step()
        max_stall = max(max_stall, sim.stall_ticks)
        if all(j.state in ('DONE','FAILED') for j in sim.jobs):
            break
    elapsed = perf_counter()-start
    return {'scenario':name,'strategy':strategy,'simulated_s':sim.time_s, **sim.snapshot()['metrics'],
            'failed':sum(j.state=='FAILED' for j in sim.jobs),'max_consecutive_stall':max_stall,
            'completion_rate_pct':100*sum(j.state=='DONE' for j in sim.jobs)/count,
            'compute_s':round(elapsed,4)}

if __name__=='__main__':
    rows=[]
    for name,count,soc in SCENARIOS:
        for strategy in STRATEGIES:
            row=experiment(name,count,soc,strategy)
            rows.append(row)
            print(f'{name:15} {strategy:17} completed={row["completed"]}/{count} time={row["simulated_s"]}s waiting={row["waiting_s"]}s',flush=True)
    out=Path('validation'); out.mkdir(exist_ok=True)
    (out/'m11_benchmark.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
    with (out/'m11_benchmark.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
    print('Saved benchmark JSON and CSV; unfinished scenarios are retained.')
