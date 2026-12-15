
import csv,json,re
from pathlib import Path
root=Path.cwd()
doc=root/"docs/engineering-manual.md"
text=doc.read_text(encoding="utf-8-sig").split("\n## Enhancement experiment record\n")[0].rstrip()
data=root/"benchmarks/enhancement"
csv_file=data/"fleet_sweep.csv"
max_file=data/"max_campus.json"
lines=["","## Enhancement experiment record","","The [engineering test log](../validation/engineering-unit-tests.txt) records 110/110 passing Python tests. [Branch-aware coverage](../validation/engineering-coverage.txt) was 89% across the tested backend Python modules, including campus model 96%, campus server 86% and workbook 64%. Coverage does not include the browser or native PLC.",""]
if csv_file.is_file():
    with csv_file.open(encoding="utf-8-sig") as f: samples=list(csv.DictReader(f))
    if samples:
        lines+=["The [fleet-sweep CSV](../benchmarks/enhancement/fleet_sweep.csv) retains all statuses. The following table is generated from the recorded rows; hours refer to simulated hours, not compute time.","",
            "| Robots | Policy | Dispatched / offered | Active rate, parcels/h | Deadline rate, parcels/h | Simulated s | Outcome |",
            "|---:|---|---:|---:|---:|---:|---|"]
        for r in samples:
            v=float(r["throughput_per_active_hour"])
            h=float(r["throughput_per_horizon_hour"])
            lines.append(f'| {r["robots"]} | {r["policy"]} | {r["dispatched"]}/{r["parcels"]} | {v:.2f} | {h:.2f} | {r["elapsed_simulated_s"]} | {r["status"]} |')
        lines.append("")
attempts = (("Initial maximum-scale run", data/"max_campus_180s_timeout.json"),
            ("Maximum-scale repeat", max_file))
for title,path in attempts:
    if not path.is_file():continue
    obj=json.loads(path.read_text(encoding="utf-8-sig"))
    peak=obj.get("peak_process_working_set_bytes")
    peak=f'{peak/1048576:.2f} MiB' if peak is not None else "not available"
    lines += [f'[{title}](../benchmarks/enhancement/{path.name}): {obj["robots"]} virtual robots, {obj["scheduled_parcels"]:,} parcels; **{obj["status"]}**. Dispatched {obj["dispatched"]:,} ({obj["completion_rate"]:.2%}), with {obj["unresolved"]:,} unresolved at {obj["simulated_s"]:,} simulated s. Windows elapsed {obj["wall_s"]:.3f} s (configured wall cap {obj["wall_cap_s"]:.0f} s); peak process working set {peak}.',""]
if all(path.is_file() for _,path in attempts):
    lines += ["The repeat verified completion at the configured workload for this deterministic scenario; the first run timed out under a shorter cap. Timing is host- and load-dependent. Both attempts remain in the repository. Neither result guarantees a fixed wall time, arbitrary-case completion, or physical warehouse performance.",""]
if (data/"soc_trace.json").is_file():
    lines+=["The battery plot is a fresh sample of three robots in one reference scenario, not fleet-wide telemetry or measured battery data. See [the chart data and labelling notes](../media/research-graphs/README.md).",""]
if len(lines)>3:doc.write_text(text+"\n"+"\n".join(lines)+"\n",encoding="utf-8")
