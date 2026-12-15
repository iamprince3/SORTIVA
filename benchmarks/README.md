# Benchmark provenance

These are software-only simulated runs, not physical commissioning or capacity guarantees.

| Case | Robots | Scheduled | Dispatched | Simulated time | Dispatched/h | Recovery moves |
|---|---:|---:|---:|---:|---:|---:|
| Older retained WH-01 baseline | 30 | 2,000 | 1,994 | 24 h (cap) | 83.08 | Not logged |
| Fresh WH-01 stress replay | 30 | 2,000 | 2,000 | 12 h 12 min 50 s | 163.75 | 8 |
| Fresh WH-01 stress replay | 10 | 2,000 | 1,187 | 24 h (cap) | 49.46 | 5 |
| Fresh ten-site NEAREST campus | 100 | 2,000 | 2,000 | 3 h 29 min 25 s | 573.02 | 0 |

The old source version was not independently rebuilt. The original historical text record is preserved for context, not as a fresh matched A/B measurement. Comparing a capped incomplete run against a run stopped at completion gives descriptive throughput, not a universal causal estimate. A recovery move is a simulator intervention, not proof of deadlock freedom. Charging during the run is distinct from later replenishment of stored battery energy.

Run `python run_sortiva_stress.py` for four single-warehouse stress cases and `python run_campus_validation.py` for the ten-site and FIFO/NEAREST experiments. These scripts create output under `validation/`; use a disposable checkout for reproducibility so fresh results do not overwrite evidence. The JSONL reports wall time from the machine used for this fresh replay; throughput uses simulated time.
