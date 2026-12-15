# Engineering acceptance audit

Scope: this public update to SORTIVA Industrial Control Room. The original local project and first public commit were preserved. Results apply to software simulation with synthetic workloads; no field data, physical equipment, safety assurance or authenticated PLC/Python bridge was validated.

## Evidence-based reassessment

These are editorial ratings on the project's own ten-point scale, not certifications or measured probabilities. The previous scores were supplied in the brief. The updated scores reflect both completed gates and the limits listed here.

| Category | Previous | Updated | Evidence | Remaining limitation |
| --- | ---: | ---: | --- | --- |
| Engineering implementation | 9.0 | 9.3 | [Contract tests](../tests/test_engineering_contracts.py), [controlled experiments](../benchmarks/enhancement/README.md) | Coarse grid and synthetic energy; maximum-workload outcome is scenario-specific. |
| Automated testing | 9.5 | 9.6 | [Unit output](engineering-unit-tests.txt), [coverage](engineering-coverage.txt), [browser checks](../scripts/browser_checks.py) | No native runtime or physical equipment assertions. Browser check invokes follow; no independent camera tracking accuracy measurement. |
| Documentation | 9.0 | 9.4 | [A4 report](../docs/SORTIVA_Engineering_Report.pdf), [manual](../docs/engineering-manual.md) | Models are not calibrated against a real facility. |
| Repository organization | 9.0 | 9.4 | [README](../README.md), [workflow](../.github/workflows/simulation.yml) | Dependency installation still required; no hosted multi-user operation. |
| Screenshot quality | 6.5 | 8.6 | [Visual evidence gallery](../media/README.md), [Excel renders](../excel/README.md) | Missing native IDE frames and any operations without a defensible capture. |
| GIF presentation | 6.0 | 8.2 | [Genuine runtime excerpts](../media/README.md) | Short scenes do not substitute for controlled benchmark runs. |
| Warehouse visual realism | 6.0 | 7.8 | [Procedural detail implementation](../frontend/control_room/industrial-details.js) | Trucks and cladding are illustrative; no site-specific layout, lighting measurements or continuous vehicle kinematics. |
| PLC visual evidence | 2.0 | 4.0 | [Reconstruction and actual build evidence](../plc/RECONSTRUCT.md), [evidence log](../plc/validation/README.md) | No clean compile result, live values or verified native IDE footage. The native binary remains private. |
| Excel visual evidence | 2.0 | 9.1 | [Workbook, formula verification and native Excel sheet renders](../excel/README.md) | No external business data or forecast payback; financial outputs depend on stated assumptions. |

## Gate results

- **Engineering:** route/energy assumptions and snapshot data reviewed. Parcel, storage, traffic, payload and energy constraints covered by regression tests and reproducible experiments. The backend is authoritative for manual hold/resume.
- **Testing:** 110 Python tests passed; aggregate branch-aware backend coverage 89%. The real-browser smoke test additionally exercised five workspaces, scene presets, simulation controls, hover and selection, reset, current XLSX download and WebSocket reconnection. Coverage is not a measure of validity of the underlying physical model.
- **Stress:** see the JSON under [controlled experiments](../benchmarks/enhancement/README.md). The 300-robot retry dispatched all 20,000 parcels in the fixed synthetic scenario. The first attempt stopped at its wall budget with 13,410 dispatched; its record is retained. Neither run certifies capacity for other workloads.
- **Documentation and figures:** original figures are supplied with source, assumptions and reproducible data. Archived source data is labelled separately from newly sampled observations.
- **Repository and dependencies:** Python/Node fresh-install paths were checked. Unused Vite development tooling was removed from the installed frontend dependencies; plain Three.js modules are served by FastAPI. The audited npm lock reported no known npm audit findings at check time.
- **Native PLC:** actual Structured Text and sanitized compiler excerpts were retained. Device.Sim selection is not evidence of completed build, login or execution. No unreviewed native package, certificate or hardware connection is part of the release.
- **Excel:** live download is ZIP/CRC checked. Native Excel verified recalculation for tariff changes, missing and zero values. All workbook figures are simulated or scenario assumptions.
- **Media:** see [gallery](../media/README.md) for exactly what each image or animation proves. Unsupported scenes and native runtime are not fabricated.
- **Privacy and licensing:** original procedural geometry only; public design references are links, not redistributed visual assets. Original MIT and third-party notices remain. The text/media release excludes private project binaries, browser profiles, credentials and commercial music. Static scans are a check, not a guarantee about unknown secrets.
- **GitHub:** see [Actions](https://github.com/iamprince3/SORTIVA/actions) for the run tied to this commit, and [Releases](https://github.com/iamprince3/SORTIVA/releases) for original and updated videos.
