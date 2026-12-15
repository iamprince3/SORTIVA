"""Controlled virtual fleet experiment; deliberately offline and bounded."""
import argparse, csv, ctypes, json, os, platform, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.campus.model import Campus, Facility, STAGES

def peak_rss_bytes():
    if os.name != 'nt':
        import resource
        r=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return r if sys.platform=='darwin' else r*1024
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
    c=Counters();c.cb=ctypes.sizeof(c)
    process=ctypes.windll.kernel32.GetCurrentProcess
    process.restype=wintypes.HANDLE
    get=ctypes.windll.psapi.GetProcessMemoryInfo
    get.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
    if not get(process(),ctypes.byref(c),c.cb): raise OSError('GetProcessMemoryInfo failed')
    return c.PeakWorkingSetSize

def audit(f):
    stages=f.stats()['stages']; assert set(stages)<=set(STAGES)
    assert sum(stages.values())==len(f.parcels)
    assert f.dispatched_count==stages.get('DISPATCHED',0)
    assert len(set(f.slots.values()))==len(f.slots)
    held_kg=sum(f.parcels[r.parcel].mass_kg for r in f.robots if r.cargo)
    assert sum(r.picked_kg-r.delivered_kg for r in f.robots)==held_kg
    assert len({r.parcel for r in f.robots if r.cargo})==sum(r.cargo for r in f.robots)
    assert all(0<=r.soc<=100 for r in f.robots)
    err=sum(r.soc*f.a.capacity_wh/100-f.a.capacity_wh+r.energy_wh-r.grid_wh*f.a.efficiency for r in f.robots)
    assert abs(err)<1e-5
    return err

def sweep(out, cap):
    rows=[]
    for n in (6,10,15,20,25,30):
        for policy in ('FIFO','NEAREST'):
            f=Facility(1,n,2000,policy); start=time.perf_counter()
            while f.t<86400 and f.dispatched_count<2000 and time.perf_counter()-start<cap:f.step()
            status='COMPLETE' if f.dispatched_count==2000 else 'HORIZON REACHED' if f.t==86400 else 'WALL TIMEOUT'
            err=audit(f);s=f.stats(); done=s['dispatched']; electricity=(s['charge_grid_wh']+s['process_wh'])/1000*f.a.electricity_inr_kwh
            rows.append(dict(robots=n,policy=policy,parcels=2000,dispatched=done,completion_rate=done/2000,elapsed_simulated_s=f.t,horizon_s=86400,throughput_per_active_hour=s['throughput_h'],throughput_per_horizon_hour=done/24,waiting_robot_s=s['wait_s'],blocked_steps=s['blocked'],conflicting_desire_pairs=s['conflicts'],robot_battery_wh=s['robot_wh'],charging_grid_wh=s['charge_grid_wh'],process_grid_wh=s['process_wh'],electricity_incurred_inr=electricity,electricity_per_dispatch_inr=electricity/done if done else None,recovery_moves=s['recovery_count'],energy_balance_error_wh=err,wall_s=time.perf_counter()-start,status=status))
            print(n,policy,done,f.t,status,flush=True)
            with (out/'fleet_sweep.csv').open('w',newline='',encoding='utf-8') as fp:
                w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def max_campus(out, cap):
    start=time.perf_counter(); c=Campus(30,2000,'NEAREST');progress=[]
    while not c.terminal and time.perf_counter()-start<cap:
        c.step()
        if c.t%3600==0:
            point=dict(simulated_s=c.t,dispatched=sum(f.dispatched_count for f in c.facilities),wall_s=time.perf_counter()-start)
            progress.append(point);print(point,flush=True)
    errors=[audit(f) for f in c.facilities]; summaries=[f.stats() for f in c.facilities]
    counts={stage:sum(f['stages'].get(stage,0) for f in summaries) for stage in STAGES}
    result=dict(policy=c.policy,facility_count=10,robots=300,scheduled_parcels=20000,dispatched=counts['DISPATCHED'],unresolved=20000-counts['DISPATCHED'],completion_rate=counts['DISPATCHED']/20000,parcel_stage_counts=counts,status=c.terminal or 'WALL TIMEOUT',horizon_s=86400,simulated_s=c.t,wall_s=time.perf_counter()-start,wall_cap_s=cap,peak_process_working_set_bytes=peak_rss_bytes(),max_abs_facility_energy_balance_error_wh=max(map(abs,errors)),python=platform.python_version(),platform=platform.system(),progress=progress,facilities=summaries)
    (out/'max_campus.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print({k:v for k,v in result.items() if k not in {'progress','facilities'}},flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('mode',choices=['fleet','max']);a.add_argument('--wall-cap-s',type=float,default=180);a.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);opts=a.parse_args()
    if not 0<opts.wall_cap_s<=3600:a.error('wall cap must be in (0, 3600]')
    opts.out.mkdir(parents=True,exist_ok=True)
    (sweep if opts.mode=='fleet' else max_campus)(opts.out,opts.wall_cap_s)
