# SORTIVA engineering scripts

| Script | Reproduction |
| --- | --- |
| [Browser checks](browser_checks.py) | Install Playwright 1.66.0 and Chromium, then run from a standard Python environment with app dependencies and the local npm installation. The test starts its own loopback server. |
| [Release checks](audit_release.py) | Run from a Git checkout to check local Markdown links, workbook archive structure and common private artifact patterns. Media review is separate. |
| [Experiment summary](summarize_experiments.py) | Regenerates documentation summaries after the benchmark scripts finish. Run only on a working copy; it edits the manual. |
| [SOC trace](record_soc_trace.py) | Repeats the synthetic facility run that supplies sampled battery telemetry. |
| [Research plots](plot_research.py) | Uses Matplotlib and exact logged CSV/JSON inputs. See the [chart provenance](../media/research-graphs/README.md). |
| [Engineering PDF](build_engineering_report.py) | Uses ReportLab and the reviewed plot PNGs to create the printable A4 engineering report. |

See [the main setup instructions](../README.md#run-locally) and [benchmark methodology](../benchmarks/enhancement/README.md).
