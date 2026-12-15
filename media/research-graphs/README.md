# Research graphics

Figures are generated with Python and Matplotlib from the checked-in data:

    python -m pip install matplotlib
    python scripts/plot_research.py

- Figures 01–03, 05–06 and 10 use the fresh deterministic fleet sweep (a common workload and horizon). Throughput is standardized to dispatched parcels divided by the common 24-hour horizon, even if a run finishes early. Waiting sums across robots and is not per robot. Electricity cost includes incurred charging and process grid energy; it excludes capital and outstanding refill cost. Blocked move attempts measure congestion by fleet size and policy; no spatial logs are implied.
- Figure 04 uses two 30-robot workloads from the archived stress-replay harness. It plots stored battery draw separately from grid demand. Lines join observations only.
- Figures 07 and 09 use the archived reference campus facility and parcel ledgers, respectively. The same layout and synthetic workload were repeated across the ten facilities, so the observations are not independent real warehouses. Milestone timing describes completed records; the chart's sample count states exclusions.
- Figure 08 uses fresh per-ID SOC samples from one small deterministic six-robot/40-parcel software scenario. Reproduce via python scripts/record_soc_trace.py. This is not measured battery telemetry and it is not drawn from the max-scale run.
- Recovery yields are local corrective moves and do not establish permanent resolution or universal deadlock freedom. Before/after historical figures are not a controlled causal experiment.
