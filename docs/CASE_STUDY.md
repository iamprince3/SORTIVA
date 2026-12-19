# SORTIVA: Follow one parcel, then vary the fleet

1. **Set the workload.** Give the virtual warehouse a fixed parcel workload and choose FIFO or NEAREST. Keep the simulation horizon unchanged so unfinished runs stay visible.
2. **Follow the workflow.** In the [browser evidence](../media/README.md), a staged parcel is scanned, moves through the simulated conveyor and storage system, and is routed through sortation to dispatch.
3. **Test the operator controls.** Inspect a robot and follow the recorded hold/resume behavior. The state originates in Python; the Three.js view is not itself the fleet simulator.
4. **Read the results.** In the published 2,000-parcel experiments, the 15-robot runs were incomplete after 24 simulated hours; both 20-robot runs finished the workload. The [benchmark procedure](../benchmarks/enhancement/README.md) records the policy, capacity settings and repeatable inputs.
5. **Interpret the report.** [Excel](../excel/README.md) and the [engineering report](SORTIVA_Engineering_Report.pdf) distinguish grid electricity from battery discharge. These are synthetic model outputs, not live facility measurements.

| What was delivered | Evidence |
|---|---|
| Real browser controls and reconnect behavior | [Engineering validation](../validation/engineering-evidence.md) |
| Policy comparison and numerical results | [Research charts and provenance](../media/research-graphs/README.md) |
| Separate native controls reference | [CODESYS evidence and boundaries](../plc/README.md) |

The motion preview is an existing browser recording. There is no verified live bridge from native CODESYS to the Python simulator, and the results do not establish operational safety or real throughput.
