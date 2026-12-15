"""Generate verified SORTIVA research figures. Run from repo with matplotlib installed.

Fresh fleet sweep and archived campus records are distinct sources; they are not pooled.
"""
import csv
import json
from pathlib import Path
import statistics
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "media/research-graphs"
BASE = ROOT / "benchmarks"
FRESH = BASE / "enhancement"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":11, "axes.spines.top":False,
                     "axes.spines.right":False,"axes.labelcolor":"#183943","xtick.color":"#274954","ytick.color":"#274954",
                     "axes.titleweight":"bold","svg.fonttype":"none"})
PALETTE = {"FIFO":"#ab581e", "NEAREST":"#007e77"}

def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def plot(title, xlabel, ylabel):
    fig, ax = plt.subplots(figsize=(9, 5.15))
    ax.set(title=title,xlabel=xlabel,ylabel=ylabel)
    ax.set_axisbelow(True)
    ax.grid(axis="y",alpha=.18)
    fig.subplots_adjust(left=.13,right=.96,top=.87,bottom=.29)
    return fig, ax

def save(fig, stem, note):
    from textwrap import fill
    fig.text(.13,.055,fill(note,95),fontsize=8.5,color="#3f5e66",ha="left", va="baseline")
    fig.savefig(OUT / (stem + ".svg"), facecolor="white", metadata={"Date":None})
    fig.savefig(OUT / (stem + ".png"), dpi=150, facecolor="white")
    plt.close(fig)

def grouped(ax, data, x, y, scale=1):
    for policy in ("FIFO","NEAREST"):
        selected=sorted((r for r in data if r["policy"]==policy and r[y] not in (None,"")),key=lambda r:float(r[x]))
        ax.plot([float(r[x]) for r in selected],
                [float(r[y])*scale for r in selected], "o-", color=PALETTE[policy], label=policy)
    ax.legend(frameon=False)

sweep_path = FRESH / "fleet_sweep.csv"
if sweep_path.exists():
    sweep=rows(sweep_path)
    sizes=sorted({int(r["robots"]) for r in sweep})
    workloads=sorted({int(r["parcels"]) for r in sweep})
    horizons=sorted({int(r["horizon_s"]) for r in sweep})
    if len(workloads)!=1 or len(horizons)!=1:
        raise ValueError("Fleet comparisons require one common workload and horizon")
    note=f"Fresh fleet sweep: {workloads[0]:,} parcels per run; {horizons[0]:,} s common horizon; {len(sweep)} deterministic runs. Incomplete scenarios retained."
    for stem,title,ylabel,col,scale in (
        ("01-fleet-throughput","Fleet size vs. horizon-normalized throughput","Dispatched parcels per horizon hour","throughput_per_horizon_hour",1),
        ("02-fleet-completion","Fleet size vs. completion","Dispatch completion (%)","completion_rate",100 if max(float(r["completion_rate"]) for r in sweep)<=1 else 1),
        ("03-fleet-waiting","Fleet size vs. robot waiting","Accumulated waiting (robot-hours)","waiting_robot_s",1/3600),
        ("05-fleet-cost","Fleet size vs. incurred electricity cost","INR per dispatched parcel","electricity_per_dispatch_inr",1),
        ("06-recovery-moves","Traffic recovery yields by policy","Recovery yield moves (count)","recovery_moves",1),
        ("10-congestion","Congestion across fleet sizes and policies","Blocked move attempts (count)","blocked_steps",1)):
        fig,ax=plot(title,"Virtual robots (one facility)",ylabel)
        grouped(ax,sweep,"robots",col,scale)
        ax.set_xticks(sizes)
        if stem.startswith("02"): ax.set_ylim(0,104)
        if stem.startswith(("06","10")): ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        extra = {"05":" Cost uses modelled process and charging-grid Wh only; excludes capital and unspent refill.",
                 "06":" Yield counts are not proof of universal deadlock freedom.",
                 "10":" Blocked counts are run aggregates, not a spatial heatmap."}.get(stem,"")
        save(fig,stem,note+extra)

fac=rows(BASE/"campus/Facilities.csv")
fig,ax=plot("Archived campus productivity","Facility","Dispatch throughput (parcels/simulated hour)")
ax.bar([r["id"] for r in fac],[float(r["throughput_h"]) for r in fac],color="#007e77")
ax.tick_params(axis="x",labelrotation=32)
save(fig,"07-campus-productivity",f"Archived reference snapshot: {len(fac)} facilities with equivalent layouts and workloads. Matching outputs do not demonstrate heterogeneous performance.")

parcels=rows(BASE/"campus/Parcels.csv")
complete=[r for r in parcels if r["dispatched_s"] and r["registered_s"] and r["stored_s"] and r["arrival_s"]]
fig,ax=plot("Time across recorded parcel milestones","Milestone interval","Elapsed simulated minutes")
pairs=[("arrival_s","registered_s"),("registered_s","stored_s"),("stored_s","dispatched_s")]
values=[[(float(r[b])-float(r[a]))/60 for r in complete] for a,b in pairs]
box=ax.boxplot(values,patch_artist=True,showfliers=False)
for artist in box["boxes"]: artist.set_facecolor("#b9dfdc")
ax.set_xticks([1,2,3],["Arrival to\nregistered","Registered to\nstorage","Storage to\ndispatch"])
save(fig,"09-parcel-lifecycle",f"Archived campus ledger: {len(complete):,}/{len(parcels):,} parcels with all four milestone times. Boxes are IQRs; whiskers use 1.5× IQR. These observations share deterministic inputs.")

archive=[json.loads(l) for l in (BASE/"stress-replay.jsonl").read_text(encoding="utf-8-sig").splitlines() if l.strip()]
pts=sorted((r for r in archive if int(r["robots"])==30),key=lambda r:r["total"])
if len({r["total"] for r in pts})>=2:
    fig,ax=plot("Archived workload and modelled energy","Offered parcels per run","Energy (kWh)")
    ax.plot([r["total"] for r in pts],[r["robot_wh"]/1000 for r in pts],"o-",label="Battery draw (not grid)")
    ax.plot([r["total"] for r in pts],[(r["charge_grid_wh"]+r["process_wh"])/1000 for r in pts],"s-",label="Charging and process grid")
    ax.set_xticks([r["total"] for r in pts])
    ax.legend(frameon=False)
    save(fig,"04-workload-energy","Archived stress replay only: one facility, 30 robots, default NEAREST policy, two workloads. Both end at dispatch completion or a common 24 h cap. Lines connect two observed endpoints; no interpolation is validated.")

soc_path=FRESH/"soc_trace.json"
if soc_path.exists():
    track=json.loads(soc_path.read_text(encoding="utf-8"))
    fig,ax=plot("Battery SOC during a sampled reference run","Simulated minutes","Battery state of charge (%)")
    for label, points in track["samples"].items():
        ax.plot([r[0]/60 for r in points],[r[1] for r in points],label=label)
    ax.set_ylim(92,101)
    ax.legend(frameon=False)
    note=(f"Fresh {track['site']} run, {track['policy']}, {track['fleet']} robots, {track['dispatched']}/{track['workload']} dispatched. "
          f"First {len(track['samples'])} robots by ID, sampled every {track['sampling_interval_s']} simulated seconds plus end-of-run. Vertical axis zoomed to 92-101%.")
    save(fig,"08-battery-soc",note)
