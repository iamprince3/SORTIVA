# SORTIVA Operations workbook

The sample is regenerated with the same Python exporter as **Export Excel** in the Live Facility. The sample uses a 10-warehouse, 100-robot, 2,000-parcel NEAREST campus run. Use the control-room button to export your current simulation without pausing or advancing it. A live export contains the current snapshot, not the sample's separately reproduced fleet experiments.

| Worksheet | Contents |
|---|---|
| Executive Dashboard | Campus totals, parcel flow chart, completion, active fleet, throughput, energy and estimated electricity/CAPEX. |
| Fleet Planning | Six fleet configurations and assumed investment; not a throughput forecast. |
| Warehouse Operations | Facility snapshots, with occupancy, throughput, wait/hold times, and conflict counters. |
| Robot Analytics | Individual robot ID, state, SOC, picks/transfers, payload mass, distance, energy and wait/hold times. |
| Parcel Analytics | Arrival, registration, storage and dispatch timestamps; a blank means the stage was not reached. |
| Assumptions | Scenario configuration, including editable tariff, robot cost and charging efficiency. Workbook edits do not rerun the simulation. |
| Recovery Events | Most recent 500 recorded events per facility; no data rows when none occurred. |
| Energy Intelligence | Stored-battery draw, grid charging, process energy, implied grid kWh per dispatched parcel and estimated refill. |
| Financial Analysis | Electricity and fleet purchase estimates; excludes labor, building, maintenance, depreciation and taxes. No payback without a cash-flow baseline. |
| Raw Data | Unmodified per-facility snapshot values. Separate facility, robot, parcel, assumptions and recovery CSVs are available via the runtime raw export. |
| Scenario Comparison | Controlled experiments where supplied; elapsed-time throughput and unfinished scenarios remain visible. Blank rates for zero denominators. |
| Data Dictionary | Definitions, units and interpretation. |

Regenerate and verify from the repository root: **python -m excel.verify_workbook**. The verifier checks ZIP integrity, XML parsing, formula caches, charts and styles, and absence of macro or external-link parts. It records the source and number of benchmark rows in **workbook_validation.json**. Values are synthetic, not industrial measurements or supplier quotes.

Native Excel 16.0 opened the 12-sheet workbook and recalculated during a controlled tariff change (₹9 to ₹18/kWh): the unrounded electricity estimate changed from ₹41.825 to ₹83.65 and returned to ₹41.825 after restoration. The following samples are Excel worksheet print renders, not screenshots of Excel's interface.

- [Executive Dashboard](../media/screenshots/excel-executive-dashboard.png)
- [Fleet Planning](../media/screenshots/excel-fleet-planning.png)
- [Energy Intelligence](../media/screenshots/excel-energy-intelligence.png)
- [Financial Analysis](../media/screenshots/excel-financial-analysis.png)
- [Robot Analytics](../media/screenshots/excel-robot-analytics.png)
- [Parcel Analytics](../media/screenshots/excel-parcel-analytics.png)
The native recalculation also preserved the difference between a missing tariff (blank output) and an explicit ₹0/kWh tariff (zero output). Test changes were made on a read-only opened session and never saved into the deliverable.
