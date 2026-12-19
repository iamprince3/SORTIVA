![SORTIVA: Industrial Control Room](media/branding/sortiva-banner.svg)

# SORTIVA · Industrial Control Room

A software-only warehouse robotics and logistics simulator by Prince Kumar. Follow a synthetic parcel from receiving to dispatch, then change the fleet size or allocation policy to see what it does to throughput, waiting and energy.

**[Engineering manual](docs/engineering-manual.md)** · **[Report (PDF)](docs/SORTIVA_Engineering_Report.pdf)** · **[Visual gallery](media/README.md)** · **[Workbook](excel/SORTIVA_Operations.xlsx)**

[![Recorded SORTIVA browser runtime showing robot controls](media/gifs/control-robot-control.gif)](media/README.md)

**[Project case study](docs/CASE_STUDY.md) · [Original clips and galleries](media/README.md) · [Downloadable recordings](https://github.com/iamprince3/SORTIVA/releases) · [Run locally](#run-locally)**

[Actual robot inspection frame](media/screenshots/16-amr-inspector.png) · [Warehouse overview](media/screenshots/05-warehouse-overview.png) · [Current-report workbook](excel/README.md)

## Research question

At what point do more robots stop helping? A larger fleet can move more parcels, but it can also spend more time waiting for aisles, storage slots or chargers. SORTIVA compares completed **and incomplete** runs at a common 24-hour horizon. It tracks operating grid electricity separately from battery discharge and reports the electricity incurred per dispatched parcel, not the full cost of operating a real warehouse.

## Architecture

```mermaid
flowchart LR
  U["Operator · Three.js control room"] <-->|REST commands + WebSocket state| A["FastAPI · localhost"]
  A <--> C["Python campus · 10 independent facilities"]
  C --> F["Queues, routes, traffic recovery and energy"]
  A --> E["Current-run Excel and raw CSV export"]
  P["Native CODESYS supervisory reference"] -.->|Independent; no verified live bridge| C
```

The Python model uses a 5-second step and a 60 × 30 grid with 5.08 m cells. A deterministic arrival schedule feeds finite-capacity receiving, scanning, conveyor, storage, sort and dispatch stages. The campus envelope is a conceptual 2,500 acres; each of its 10 warehouses is modelled at a nominal 500,000 ft². The renderer shows one selected warehouse, not the entire campus fleet at once.

### The math behind the scene

| Model | What it does |
| --- | --- |
| Allocator | FIFO selects the first eligible idle robot; NEAREST ranks by route distance, then state of charge and ID for ties. |
| Navigation and traffic | Breadth-first distance fields and occupancy-aware detours guide motion. Conflict checks and circular-wait recovery handle selected grid cases. Universal deadlock freedom is not established. |
| Energy | Draw in Wh is integrated from simulated power and time. Robot battery draw, charging-grid energy and process-grid energy are tracked separately; only the last two enter grid electricity cost. |
| Conservation | The checks reconcile parcel stages, unique storage reservations, carried payload mass, dispatch counts and net battery energy with charging efficiency. |

See the [manual](docs/engineering-manual.md) for equations, assumptions and SI units.

## Native CODESYS evidence

The [native export and evidence log](plc/README.md) cover the real CODESYS project. [Reconstruction instructions](plc/RECONSTRUCT.md) describe the device tree, types, function blocks and task setup. CODESYS confirmed software-simulation selection on the isolated device, but a clean build and live native runtime were not verified. The PLC work is separate from the Python simulator. This repository does not distribute private native archives, credentials, firmware or vendor binaries.

## Live facility and operator controls

Python owns the state. Changing a hold in the control room changes the simulation, not just the picture. Choose a facility, open its entrance, jump to receiving, storage, sortation, charging or the docks, and inspect a robot. The other four workspaces expose navigation, energy, the campus map and routes. Active conveyor items, occupied racks and sorting queues are drawn from the selected facility's state; the trucks and architecture are illustrative.

Warehouse design references: [Amazon's public fulfillment-center photo tour](https://www.aboutamazon.com/news/operations/amazon-fulfillment-center-photo-tour) and [Three.js instancing documentation](https://threejs.org/docs/pages/InstancedMesh.html). Original procedural geometry; no company identity, assets or endorsement.

## Excel analytics

The [included workbook and validation notes](excel/README.md) cover the executive dashboard, facility and robot analytics, parcel lifecycle, energy, fleet planning, financial assumptions and recovery events. Use **Current Excel report** for your active run. Sample data is simulated. Capital and tariff inputs are editable assumptions, not supplier quotes.

## Controlled experiments and validation

| Robots per facility | FIFO dispatched | NEAREST dispatched |
| ---: | ---: | ---: |
| 6 | 729 / 2,000 | 731 / 2,000 |
| 10 | 1,182 / 2,000 | 1,187 / 2,000 |
| 15 | 1,670 / 2,000 | 1,676 / 2,000 |
| 20 | 2,000 / 2,000 | 2,000 / 2,000 |
| 25 | 2,000 / 2,000 | 2,000 / 2,000 |
| 30 | 2,000 / 2,000 | 2,000 / 2,000 |

All cases used the same 2,000-parcel input and 24-hour simulation deadline. Under NEAREST, 20 robots completed at 82,295 simulated seconds and 30 completed at 43,970. The smaller fleets reached the deadline with unfinished parcels. Results apply to the tested assumptions and do not establish a universally optimal fleet size or real operating cost.

![Controlled fleet-size throughput as recorded by the simulation](media/research-graphs/01-fleet-throughput.png)

**Maximum input test:** the [completed synthetic run](benchmarks/enhancement/max_campus.json) dispatched 20,000 / 20,000 parcels with 300 virtual robots across 10 independent facilities in 43,970 simulated seconds. It took 75.0 wall seconds with 44.80 MiB peak Python process working set. The [first attempt](benchmarks/enhancement/max_campus_180s_timeout.json) stopped at the 180-second wall budget with 13,410 dispatched. Both outcomes are retained; neither is a capacity guarantee for a different scenario or real facility.

[Reproduce the fleet sweep and maximum campus run](benchmarks/enhancement/README.md). [Browse research charts and data provenance](media/research-graphs/README.md). Earlier results remain in [benchmarks](benchmarks/); they are historical and should not be used for uncontrolled before/after claims.

**110/110 Python tests passed**, with 89% measured backend coverage including branch accounting. [Test evidence](validation/engineering-evidence.md) · [Browser checks](scripts/browser_checks.py) (real operator actions, Excel download and WebSocket reconnection).

## Run locally

Use Python 3.14 and Node.js 24. The browser UI is served locally by FastAPI; no separate frontend dev server is necessary.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm ci --prefix frontend --ignore-scripts
.\.venv\Scripts\python.exe run_control_room.py
```

Open [http://127.0.0.1:8003/](http://127.0.0.1:8003/). The API reference is at [http://127.0.0.1:8003/docs](http://127.0.0.1:8003/docs). Keep the simulator on localhost. On Linux use the corresponding `.venv/bin/python`; GitHub Actions runs the automated checks on Linux. The clean Windows setup used the [recorded Python dependencies](validation/dependency-versions.txt) and committed npm lockfile.

```text
python -m unittest discover -s tests -v
npm --prefix frontend run check
python -m pip install playwright==1.66.0
python -m playwright install chromium
python scripts/browser_checks.py
```

## Documentation and limits

[Architecture diagrams](docs/engineering-diagrams.md) · [Engineering audit](validation/enhancement-audit.md) · [Visual evidence](media/README.md) · [Video releases](https://github.com/iamprince3/SORTIVA/releases)

SORTIVA is an academic engineering simulator, not a deployed warehouse or a safety system. The grid does not represent continuous vehicle dynamics, turning radii, braking or real separation. No physical hardware validation or authenticated PLC-to-Python bridge is claimed. Energy, cost and workload figures are synthetic. Outcomes apply only to the published scenarios and assumptions.

[Contributing](CONTRIBUTING.md) · [Citation](CITATION.cff) · [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
