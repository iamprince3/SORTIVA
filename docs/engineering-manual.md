# SORTIVA engineering manual

SORTIVA is a software-only research simulator for exploring trade-offs between fleet size, contention, throughput, warehouse staging, and modelled energy. Adding robots increases transport capacity but also increases competition for shared cells, slots, and chargers. No physical machinery, real warehouse, safety certification, or deployment is represented.

## Architecture and operation

The current launcher serves a local FastAPI process at 127.0.0.1:8003. The browser loads the control room and its installed Three.js modules, reads geometry, and receives successive JSON snapshots over WebSocket. Operator actions are HTTP requests against an in-memory Campus instance. The snapshots and controls use a shared async lock; the workbook is built from a copied snapshot outside that lock. The earlier simulators and native PLC reference are different artifacts, not active dependencies of this integration.

In Live Facility, open the virtual entrance, orbit or inspect a robot. Click a robot to hold it and use the inspector to resume. In Mapping, pick facilities 1–10; choosing a facility changes the view, not the scope of the simulation. Navigations can locate, hold or resume a robot; future path previews are tentative. In Energy, inspect simulated state of charge (SOC). Under Scenario, choose the queue policy and workload and apply to reset the run. Use Run/Pause or step once while paused. Export before reset or restart. Fullscreen and walkthrough are browser presentation features, not industrial controls.

The conceptual campus is 2,500 acres (108,900,000 ft²) with ten independent 1,000 × 500 × 40 ft buildings, 500,000 ft² each and 5,000,000 ft² total (4.59% of site). Each site is a 60 × 30 grid with 5.08 m cells, 144 virtual storage slots, 6 inbound points, 6 sort points, 9 charging cells, and separate parking. Default: 10 robots and 200 parcels per site, or 100 robots and 2,000 parcels campus-wide. Settings accept 1–30 robots and 1–2,000 parcels per site (up to 300 and 20,000 campus-wide by arithmetic, not validated sustained capacities). Site-prefixed IDs distinguish similarly named robots. There is no network of robots or parcel delivery between facilities.

## Mathematical model

Time advances in 5-second increments; a successful move is one grid cell, giving a nominal moving speed of 5.08 m / 5 s = 1.016 m/s. A stopped or blocked robot covers no distance. Parcel flow includes receiving, registration, conveyor processing, a reserved storage slot, robot transfer into storage, storage dwell, robot transfer to sorting, dispatch queue, and final exit. Forty parcels arrive every 300 simulated seconds as synthetic batches. Facility throughput is final dispatched parcels × 3,600 / elapsed simulated seconds, zero when time is zero. Robot deliveries count transfers, not final parcel exits.

Graph distances exclude fixed obstacles. The ordinary route follows a precomputed distance field; an obstacle-aware detour is used when required. The live campus chooses moves with rotating priority and bars entry into an occupied start cell or a cell already taken this step. This excludes vertex overlap and direct swaps at this resolution; it does not prove liveness or continuous safety. The earlier space-time reservation implementation is a separate reference, not the live controller. Read the applicable source before comparing engines.

Task policies are FIFO and NEAREST. The scheduler checks battery energy sufficiency before assigning a task. For first leg d1, second leg d2, and charger approach dc in cells, the energy-admission estimate in Wh is 1.5 × [150(d1+dc)+(150+3m)d2] × 5/3600 + 0.10 × 3000, with payload m in kg under defaults. It is not a certified range forecast. For a loaded 10 kg robot, one moving step consumes (150 + 3×10) × 5 / 3,600 = 0.25 Wh. An idle 35 W step uses about 0.049 Wh. SOC changes by 100 × energy stored or drawn / battery capacity (3,000 Wh) and is bounded to 0–100%. At the default 800 W charger and 90% efficiency, at most 1.0 Wh is stored per step; actual grid draw is stored Wh / 0.90. Station selection excludes reserved and occupied stations. Low charge or a deferred energy-admission decision may trigger charging. An operator hold prevents motion but does not eliminate energy use.

Wait-for edges arise from occupied goals after at least three wait steps. The controller detects supported cycles and attempts a deterministic yield to a free adjacent cell while preserving task and cargo; held robots are not moved. A recovery counter records yield moves. It is not a count of proven permanent resolutions and does not guarantee all runs finish.

Cost is illustrative. The tariff default is ₹9/kWh and robot purchase assumption ₹1,500,000/unit. Use charge-grid energy and process energy for incurred modelled grid costs. Keep battery draw and outstanding replenishment separate to avoid double counting. The model excludes labour, HVAC, maintenance, taxes, financing and supplier price evidence.

## Interface reference

Start the published control room from its repository root using the root README's dependency setup and launcher. Keep the bind on localhost; do not attach physical equipment. If startup reports missing Three.js assets, install the lockfile declared frontend dependencies using the README instructions. If 8003 is occupied, identify the listening process first; do not shut down unrelated services. Use Chrome or Edge with WebGL available. If an action fails, inspect the local terminal and the browser's request status. A 409 means pause before stepping or reset a completed/capped run. A 404 for Hold indicates an unknown ID.

| Route | Contract |
|---|---|
| GET / | Control-room HTML |
| GET /campus/state | Current snapshot |
| GET /campus/geometry | Campus dimensions and grid geometry |
| POST /campus/configure | robots, parcels, policy, robot_cost_inr, electricity_inr_kwh; resets run |
| POST /campus/select | facility (1–10) |
| POST /campus/run, /campus/pause, /campus/step | Run, pause, or advance one tick |
| POST /campus/speed | speed (1–3000), target acceleration |
| POST /campus/hold | robot ID and held boolean |
| POST /campus/door | open boolean for selected facility |
| WS /campus/stream | Snapshot stream, nominally every 200 ms |
| GET /campus/export | ZIP of consistent CSV snapshot |
| GET /campus/workbook | Fresh generated XLSX snapshot |
| GET /operations-workbook | Static reference workbook, if supplied with checkout |

Policy must be FIFO or NEAREST; the server rejects invalid policy with 400. Input-shape issues are rejected by schema validation. There is no remote authentication mechanism; this is a localhost research server.

## Records and reporting

Current runtime state is not persisted in SQLite. Earlier SQLite files are separate historical artifacts; their records are not the live campus database. Do not publish workstation DB copies. The logical schema for the current in-memory model and exported snapshots is: Campus owns ten Facilities; each Facility owns Robots, Parcels and its bounded Recovery Events. A parcel references optional inbound/outbound robot IDs and records timestamps in simulated seconds. A missing timestamp means the stage was not reached. Facility counters provide aggregate stats; Assumptions holds scenario constants. See the source schema of the export function for exact column labels. The report includes Executive Dashboard, Fleet Planning, Warehouse Operations, Robot Analytics, Parcel Analytics, Assumptions, Recovery Events, Energy Intelligence, Financial Analysis, Raw Data, Scenario Comparison and Data Dictionary. The bundled sample includes the verified controlled comparison data; a live snapshot does not automatically rerun the fleet sweep. The dynamic report uses XlsxWriter and can be exported before completion; it is not a live connection or a scheduled automatic report. The bundled reference workbook is not necessarily the currently displayed scenario. Excel 16.0 verified the example tariff response: INR 41.825 at INR 9/kWh; doubling the tariff doubled the formula output to INR 83.65; blank and zero tariffs remained distinct. The original rate was restored. The figure is modelled incurred electricity, not a supplier bill or payback estimate.

## Native control reference and reproducibility

The seven staged Structured Text exports and object tree are separate reference artifacts, not a live PLC interface used by the current Python/Three.js launcher. Use only an isolated software simulation in CODESYS. Do not infer an authenticated PLC–Python data exchange from endpoint discovery, a TCP listener, or the presence of connector scripts. The native binary is withheld pending clearance. The enhancement checks opened a copy in CODESYS V3.5 SP22 Patch 5 and selected simulation on the sole device. This confirms the project and simulation selection, not a clean compile or a cyclic pass. Check the [native validation record](../plc/validation/README.md) and [reconstruction guide](../plc/RECONSTRUCT.md) for the final evidence and exact reproduction steps.

Run the root README's automated test command from the repository root. Benchmarks are synthetic. Preserve both complete and incomplete outcomes plus policy, workload, facility count and model version. Historical comparison: 30 simulated robots with 2,000 parcels yielded 1,994 dispatched at 86,400 simulated seconds in the baseline; the revised historical run reported 2,000 at 43,970 seconds and eight yield moves. The implied throughputs are about 83.08 and 163.75 parcels per simulated hour. These are historical evidence, not new measurements from this documentation pass; task selection, energy admission and recovery all changed, so the comparison does not isolate recovery. In the baseline release checks, 67 automated tests passed. The full default campus dispatched 2,000 of 2,000 parcels at 12,565 simulated seconds. A fresh single-site 30-robot experiment reproduced 2,000 dispatches at 43,970 simulated seconds (163.748/h, eight recovery yield moves).

No surveyed architecture, continuous physics, physical commissioning, real sensors, guaranteed deadlock freedom, authenticated live PLC linkage, commercial affiliation, or peak-capacity certification. [Amazon's overview of fulfillment robotics](https://www.aboutamazon.com/news/operations/amazon-robotics-robots-fulfillment-center) provides industry context, not model inputs.



## Experimental design and engineering requirements

Requirements are evidence-led: preserve parcel identity and the single-dispatch invariant; respect exclusive grid occupancy; retain task and cargo on supported yield moves; constrain SOC to its physical model range; show Hold in backend state; keep the application on localhost; and reconcile export formulas with their raw rows. These are software requirements, not a warehouse safety case.

A policy comparison is valid only when both policies see the same topology, initial charge, parcel workload and arrivals, time step, and 24-hour horizon. Run at 6, 10, 15, 20, 25 and 30 robots with each policy. Distinguish active throughput from served volume normalized to the common horizon. Report unfinished scenarios alongside completed ones. A controlled fleet sweep compares policies in one deterministic model; it is not a random sample and does not support population-level confidence intervals or statistical significance claims. The archived campus ledger supports descriptive medians and interquartile spreads only. Facility-to-facility equality in identical layouts is a reproducibility check, not evidence of consistent production performance.

| Symbol | Meaning and units |
|---|---|
| Δt | Integration step, 5 s |
| Δx | Grid-edge length, 5.08 m |
| t, H | Elapsed simulated seconds and fixed scenario horizon, respectively |
| D, Q | Final dispatched parcels and configured offered workload, counts |
| P, E | Assumed power in W and modelled energy in Wh |
| C | Rated modelled battery capacity in Wh |
| η | Charging efficiency, dimensionless |
| r | Assumed electricity tariff, INR/kWh |

**Eq. 1.** Motion and power-to-energy conversion: nominal moving speed = Δx/Δt; per-step energy E = PΔt/3,600 Wh. For one-cell moves, the implied speed is 1.016 m/s.

**Eq. 2.** Charge accounting: E_stored = min(remaining Wh capacity, η P_charge Δt/3,600); E_grid = E_stored/η. SOC percentage change equals 100 times the signed change of stored energy divided by C. Charge-grid energy and battery discharge must not be summed as electrical demand.

**Eq. 3.** Active throughput = 3,600D/t; horizon-normalized throughput = 3,600D/H. Completion = 100D/Q percent. Report active throughput as undefined when t = 0 and cost per dispatch as undefined when D = 0.

**Eq. 4.** Incurred electricity estimate = r(E_charge-grid + E_process)/1,000 INR. Dividing by D gives modelled electricity cost per dispatched parcel, not total delivered cost. Pending recharge, depreciation, labour and building operation are separate and are not implied.

**Eq. 5.** A parcel-list reconciliation is Q = Σ(stage population), counting unique IDs exactly once across the configured set, including future arrivals. If mass is stable per parcel, summing mass over those same disjoint stages must reproduce the total synthetic workload mass. This identity does not validate the mechanical transport rate.

## Research sources and next steps

1. Peter E. Hart, Nils J. Nilsson and Bertram Raphael, [A Formal Basis for the Heuristic Determination of Minimum Cost Paths](https://doi.org/10.1109/TSSC.1968.300136), IEEE Transactions on Systems Science and Cybernetics, 1968. Background for heuristic grid search.
2. Roni Stern and collaborators, [Multi-Agent Pathfinding: Definitions, Variants, and Benchmarks](https://www.cs.du.edu/~sturtevant/papers/stern-mapf.pdf), SoCS, 2019. Background for vertex and edge conflicts. SORTIVA's live heuristic is not presented as a complete MAPF solver.
3. NIST, [Mobility Performance of Robotic Systems](https://www.nist.gov/programs-projects/mobility-performance-robotic-systems). Context for physical evaluation excluded from this work.
4. Amazon, [Fulfillment-center robotics overview](https://www.aboutamazon.com/news/operations/amazon-robotics-robots-fulfillment-center). Context for process stages, not a source of model coefficients or affiliation.

Next, expand the sampled per-robot SOC telemetry to cover a full workload and log reservation events; introduce distinct arrival traces, layout variation and paired experiments; then compare local yielding against a stronger scheduler at common operating costs. Quantify runtime and memory separately from simulation time. Neither such a comparison nor physical AMR commissioning is part of the present release.

## Enhancement experiment record

The [engineering test log](../validation/engineering-unit-tests.txt) records 110/110 passing Python tests. [Branch-aware coverage](../validation/engineering-coverage.txt) was 89% across the tested backend Python modules, including campus model 96%, campus server 86% and workbook 64%. Coverage does not include the browser or native PLC.

The [fleet-sweep CSV](../benchmarks/enhancement/fleet_sweep.csv) retains all statuses. The following table is generated from the recorded rows; hours refer to simulated hours, not compute time.

| Robots | Policy | Dispatched / offered | Active rate, parcels/h | Deadline rate, parcels/h | Simulated s | Outcome |
|---:|---|---:|---:|---:|---:|---|
| 6 | FIFO | 729/2000 | 30.38 | 30.38 | 86400 | HORIZON REACHED |
| 6 | NEAREST | 731/2000 | 30.46 | 30.46 | 86400 | HORIZON REACHED |
| 10 | FIFO | 1182/2000 | 49.25 | 49.25 | 86400 | HORIZON REACHED |
| 10 | NEAREST | 1187/2000 | 49.46 | 49.46 | 86400 | HORIZON REACHED |
| 15 | FIFO | 1670/2000 | 69.58 | 69.58 | 86400 | HORIZON REACHED |
| 15 | NEAREST | 1676/2000 | 69.83 | 69.83 | 86400 | HORIZON REACHED |
| 20 | FIFO | 2000/2000 | 86.95 | 83.33 | 82810 | COMPLETE |
| 20 | NEAREST | 2000/2000 | 87.49 | 83.33 | 82295 | COMPLETE |
| 25 | FIFO | 2000/2000 | 108.61 | 83.33 | 66295 | COMPLETE |
| 25 | NEAREST | 2000/2000 | 109.04 | 83.33 | 66030 | COMPLETE |
| 30 | FIFO | 2000/2000 | 163.58 | 83.33 | 44015 | COMPLETE |
| 30 | NEAREST | 2000/2000 | 163.75 | 83.33 | 43970 | COMPLETE |

[Initial maximum-scale run](../benchmarks/enhancement/max_campus_180s_timeout.json): 300 virtual robots, 20,000 parcels; **WALL TIMEOUT**. Dispatched 13,410 (67.05%), with 6,590 unresolved at 29,570 simulated s. Windows elapsed 181.404 s (configured wall cap 180 s); peak process working set 42.71 MiB.

[Maximum-scale repeat](../benchmarks/enhancement/max_campus.json): 300 virtual robots, 20,000 parcels; **COMPLETE**. Dispatched 20,000 (100.00%), with 0 unresolved at 43,970 simulated s. Windows elapsed 74.999 s (configured wall cap 360 s); peak process working set 44.80 MiB.

The repeat verified completion at the configured workload for this deterministic scenario; the first run timed out under a shorter cap. Timing is host- and load-dependent. Both attempts remain in the repository. Neither result guarantees a fixed wall time, arbitrary-case completion, or physical warehouse performance.

The battery plot is a fresh sample of three robots in one reference scenario, not fleet-wide telemetry or measured battery data. See [the chart data and labelling notes](../media/research-graphs/README.md).
