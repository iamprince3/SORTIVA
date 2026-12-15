# Controlled fleet-size and maximum campus experiments

Run from the repository root after installing the normal dependencies:

```text
python benchmarks/enhancement/run_experiments.py fleet --wall-cap-s 60
python benchmarks/enhancement/run_experiments.py max --wall-cap-s 180
```

The fleet sweep uses WH-01, 2,000 deterministic parcels, identical arrivals, initial full batteries, geometry, tariffs and 24 h simulation horizon for both policies at every fleet size. FIFO means selecting the first eligible idle robot from the ordered fleet; NEAREST means selecting the nearest eligible idle robot, breaking ties by higher charge then robot ID. Both policies share the same parcel queue rules. Larger fleets use the same ordered prefix of parking positions. Each row retains its actual stop status; a completed case stops counting operating energy on completion. The active-hour throughput uses elapsed simulation time; the fixed-horizon column is parcels dispatched by the deadline divided by 24. Neither is interchangeable with wall-clock compute throughput.

Waiting is accumulated in robot-seconds, not elapsed facility time. Blocked steps and conflicting next-cell desires are distinct congestion proxies; conflicts do not mean collisions. Electricity incurred covers process-grid plus charging-grid energy already incurred, at the synthetic tariff. It excludes initial stored battery energy, future recharge, labor, maintenance and CAPEX. Electricity per dispatch is undefined for zero dispatched parcels. Robot battery draw is reported separately; it is not added directly to grid energy.

The maximum campus run spawns ten independent, deterministic facilities, each with 30 robots and 2,000 parcels. It records progress every simulated hour and caps wall time rather than guaranteeing completion. Reported peak process working set is the operating system's process high-water mark, not system RAM or browser memory. Wall time is hardware- and load-specific; other Windows tasks ran concurrently. Neither experiment tests live PLC integration, external equipment or universal deadlock freedom.

The release audit reconciles each facility's parcel-stage partition, dispatch totals, unique storage reservations, mass carried versus pick/drop counters, and net battery energy with charge efficiency. Max-scale checks compare against per-facility data and report unresolved parcel stage counts.
## Observed sweep outcome

Both policies dispatched all 2,000 parcels with 20, 25 and 30 robots. The 6-, 10- and 15-robot runs reached the horizon under both policies. NEAREST improved dispatch counts slightly for those partial cases and finished the other three scenarios 515, 265 and 45 simulated seconds sooner, respectively. These are single deterministic scenarios per cell, not confidence intervals. NEAREST does not uniformly reduce recovery moves: at 25 robots the sweep recorded 13 NEAREST recoveries versus 7 FIFO. Use the CSV to see the throughput, movement and energy trade-offs together rather than ranking from completion alone.

The first maximum-scale attempt used a 180-second wall cap during concurrent Windows work. It reached 13,410 dispatches (67.05%) at 29,570 simulated seconds, with 6,590 parcels unresolved and a 44,785,664-byte process peak working set. These numbers establish progress through that attempt, not completed capacity.

The repeat run with a 360-second wall cap completed all 20,000 parcels in all ten virtual facilities. It advanced 43,970 simulated seconds (12 h 12 min 50 s). Its measured wall time was 74.999 s, peak process working set was 46,981,120 bytes (44.80 MiB), and unresolved work was zero. The maximum absolute facility-level energy reconciliation residual was about 1.2e-9 Wh. See [completed run](max_campus.json) and the [earlier interrupted run](max_campus_180s_timeout.json). Different host loads make the two wall times incomparable as a software speedup. Each facility had the same deterministic workload profile; this test does not demonstrate robustness to all layouts, workload distributions or concurrent browser sessions.
