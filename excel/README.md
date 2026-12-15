# Excel report

`SORTIVA_Operations.xlsx` was regenerated from a fresh 10-warehouse, 100-robot, 2,000-parcel NEAREST simulation. Every parcel reached dispatch at 12,565 simulated seconds. See the JSON verification record and `backend/campus/workbook.py`. The live control room also offers a workbook from its current snapshot.

| Sheet | Data dictionary |
|---|---|
| Operations | Campus scheduled, received, registered and dispatched parcels; completion and hourly throughput; active fleet; battery draw, charging-grid and process-grid kWh; energy cost; estimated fleet investment; recoveries and wait hours. |
| Fleet Planning | Changes in campus robot count and capital expense at selected fleet sizes, not throughput predictions. |
| Facilities | Facility IDs, aggregate counts by dispatch lifecycle, elapsed simulated seconds, throughput per simulated hour, energy Wh and wait/hold durations in simulated seconds. |
| Robots | Per-facility robot identities and simulated state/route activity, battery and work metrics. |
| Parcels | Parcel ID, facility, synthetic parcel class and lifecycle results; empty timestamp cells represent stages not yet reached. |
| Assumptions | Editable electricity tariff (INR/kWh), robot CAPEX assumption (INR), and charging efficiency (fraction). No supplier quotations. |
| Recovery_Events | Simulated seconds, robot ID, source/target cell and size of detected circular wait. No records in the released campus run. |

The verifier checks workbook ZIP integrity, XML parsing, chart and style parts, lack of macros and external link parts, and cached formulas for counts, throughput and electricity costs. Excel visual rendering and recalculation in Microsoft Excel were not independently exercised here. Open the workbook in Excel for editable assumptions and recalculation.
