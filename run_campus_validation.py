"""Reproducible completed and incomplete synthetic scenarios, with raw CSV exports."""
import json,csv,time
from pathlib import Path
from backend.campus.model import Campus,Facility
from backend.campus.server import export_rows,csv_bytes
ROOT=Path(__file__).resolve().parent;dest=ROOT/'validation'/'campus';dest.mkdir(parents=True,exist_ok=True)
# Actual 10-warehouse run, all independent sites concurrently advanced.
c=Campus(10,200,'NEAREST');start=time.perf_counter()
while not c.terminal:c.step()
rows=export_rows(c)
for name,data in rows.items():(dest/(name+'.csv')).write_bytes(csv_bytes(data))
summary={'terminal':c.terminal,'campus_time_s':c.t,'facilities':len(c.facilities),'fleet':sum(x['robots'] for x in rows['Facilities']),'received':sum(x['received'] for x in rows['Facilities']),'registered':sum(x['registered'] for x in rows['Facilities']),'dispatched':sum(x['dispatched'] for x in rows['Facilities']),'robot_energy_wh':sum(x['robot_wh'] for x in rows['Facilities']),'charge_grid_wh':sum(x['charge_grid_wh'] for x in rows['Facilities']),'process_energy_wh':sum(x['process_wh'] for x in rows['Facilities']),'waiting_robot_s':sum(x['wait_s'] for x in rows['Facilities']),'execution_wall_s':time.perf_counter()-start}
bench=[]
for n in (6,10,20,30):
    for policy in ('FIFO','NEAREST'):
        f=Facility(1,n,200,policy)
        # identical workload, explicit common 24h simulation horizon; retain incomplete runs.
        while f.t<86400 and f.stats()['dispatched']<200:f.step()
        x=f.stats();bench.append(dict(robots=n,policy=policy,parcels=x['total'],dispatched=x['dispatched'],simulated_s=x['seconds'],throughput_h=x['throughput_h'],waiting_robot_s=x['wait_s'],robot_wh=x['robot_wh'],process_wh=x['process_wh'],charge_grid_wh=x['charge_grid_wh'],status='COMPLETE' if x['dispatched']==200 else 'HORIZON REACHED'))
(dest/'Capacity_Experiments.csv').write_bytes(csv_bytes(bench));(dest/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2));print(*bench,sep='\n')
