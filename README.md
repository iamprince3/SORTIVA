![SORTIVA: Industrial Control Room](media/branding/sortiva-banner.svg)

# SORTIVA · Industrial Control Room

**A software-only robotics and logistics research simulator by Prince Kumar.**

SORTIVA models independent warehouse operations across a ten-facility campus. It follows synthetic parcels from arrival through receiving, virtual scanning and conveyor movement, storage, retrieval, sortation and dispatch. An interactive Three.js control room exposes individual virtual robots, parcel routing, traffic recovery, energy assumptions and downloadable operational reports.

[Engineering manual](docs/engineering-manual.md) · [A4 report (PDF)](docs/SORTIVA_Engineering_Report.pdf) · [Technical diagrams](docs/engineering-diagrams.md) · [Automated test evidence](validation/unit-tests.txt) · [Simulation workbook](excel/SORTIVA_Operations.xlsx)

## Runtime preview

![Actual browser recording of the virtual warehouse entrance](media/gifs/entrance.gif)

[Runtime gallery and browser test scope](media/README.md) · [CODESYS reference source and provenance](plc/README.md)

## Research question

When does adding more robots help, and when does it increase waiting, charging contention or congestion? Compare scenarios at a fixed workload and simulation horizon. Inspect unfinished parcels alongside throughput rather than ranking runs by throughput alone. The site geometry, parcel arrivals, power values and prices are synthetic; they are not measured performance, facility plans or vendor quotes.

## Campus configuration

| Metric | Configuration |
| --- | --- |
| Campus envelope | 2,500 acres, conceptual |
| Facilities | 10 independent warehouses, 500,000 ft² nominal footprint each |
| Default campus workload | 100 virtual robots and 2,000 virtual parcels in total |
| Input bounds | 1–30 robots and 1–2,000 parcels per warehouse; 300 robots and 20,000 parcels aggregate |
| Internal clock and motion grid | 5 s simulation step; 60 × 30 cells, 5.08 m per cell |
| Scheduler | FIFO or nearest-policy selection |

Configured bounds are not certified production capacity. Robot identities combine a facility ID and a local unit number; ASTER through LYNX cycle as human-readable labels.

## Architecture

```mermaid
flowchart LR
  U["Local operator / Three.js control room"] <-->|"REST commands and WebSocket snapshots"| A["FastAPI, loopback only"]
  A <--> C["Python campus scheduler"]
  C --> W["10 independent warehouse simulations"]
  W --> R["Parcel stages, robot motion, energy and recovery"]
  A --> E["Current-run Excel and CSV exports"]
  P["CODESYS supervisory reference"] -.->|"Separate reference; no live bridge"| C
```

The active campus treats state as in-memory and exports snapshots. Historical SQLite-based prototypes are separate; no private or generated databases ship. The PLC reference is separate from the Python runtime and does not provide safety, real equipment I/O or proven authenticated OPC UA integration.

## Models and operational evidence

- **Traffic:** BFS distance fields guide nominal routes. The campus uses occupancy-aware movement and temporary detours, with cycle detection and recovery. Same-tick conflicts, holds and incomplete runs are explicit modelling concerns; deadlock freedom is not guaranteed. The earlier single-warehouse comparison includes space-time reservations, a separate implementation from the campus route model.
- **Energy:** Power integrates over each simulated step as Wh. Battery discharge, grid energy during charging and process loads are different quantities. Supplier prices and tariffs are editable scenario inputs, not market or field measurements.
- **Control room:** View/select warehouses, inspect individual fleet units, follow a robot or inspect routes, and pause, step, or hold/resume a virtual robot. For verified UI actions and remaining gaps, see the evidence gallery and manual.
- **Excel:** The current workbook endpoint exports the in-memory run. The included sample workbook comes from a reproducible simulation and retains source rows, financial assumptions and validation metadata.

## Fresh verification

| Scenario | Outcome |
| --- | --- |
| Default campus, NEAREST, 10 robots and 200 parcels per facility | 2,000 / 2,000 dispatched; campus reaches terminal state at 12,565 simulated seconds |
| WH-01, 30 robots, 2,000 parcels | 2,000 / 2,000 dispatched; 43,970 simulated seconds; 163.748 parcels/simulated hour; 8 recorded recovery movements |
| WH-01, 10 robots, 2,000 parcels | 1,187 / 2,000 dispatched at the 24-hour cutoff; 49.458 parcels/simulated hour; 5 recorded recovery movements |

These scenarios are not a field benchmark. The preserved earlier 1,994/2,000 result (83.08 parcels/hour at the 24-hour cutoff) is historical only; the old code was not rerun in a controlled A/B test. See [benchmark artifacts](benchmarks/) for raw records and scope. **67 automated tests passed** in the isolated validation run; that count is for software tests, not native PLC or browser tests.

## Run locally

Verified baseline: Python 3.14 and Node.js 24. From the repository root:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm ci --prefix frontend
.\.venv\Scripts\python.exe run_control_room.py
```

Open `http://127.0.0.1:8003/`. API reference: `http://127.0.0.1:8003/docs`. Keep this simulator on localhost. On macOS/Linux, use the corresponding `.venv/bin/python` and local Node installation; those operating systems are not part of this release's validation.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe run_campus_validation.py
.\.venv\Scripts\python.exe run_sortiva_stress.py
```

The last two commands write synthetic benchmark outputs under the local validation directory. Run them on a working copy if you want to retain the packaged evidence unchanged.

## Repository map

| Directory | Contents |
| --- | --- |
| `backend/` | Campus model, API, workbook generator and reference comparison code |
| `frontend/control_room/` | Local control room and Three.js UI |
| `plc/` | Separate PLC reference and its verification scope, where included |
| `docs/` | Operator, architecture and modelling notes plus diagrams |
| `validation/`, `benchmarks/`, `tests/` | Checks, reproducible scenarios and evidence |
| `media/`, `excel/` | Genuine screen captures, graphics and workbook |

## Limits and future work

No physical validation, commercial deployment, robot dynamics certification, authenticated PLC-to-Python bridge, or real warehouse integration is claimed. The coarse grid cannot represent traction, turning radii, braking or continuous separation. Campus facilities are independent, and energy and prices are illustrative. Future work: common-horizon traffic comparisons, statistically designed workload sweeps, a verified secure simulator interface, and measured model calibration.

For contribution, citation and usage, see [CONTRIBUTING](CONTRIBUTING.md), [CITATION.cff](CITATION.cff), [LICENSE](LICENSE) and [third-party notices](THIRD_PARTY_NOTICES.md).
