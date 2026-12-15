# Reconstruct the native CODESYS reference

The native project and account/device configuration are intentionally absent from the public repository. Only the original authors' extracted IEC 61131-3 Structured Text and reviewed logs are shared. These steps reconstruct a standalone six-robot software demonstration, not the Python warehouse control room. No gateway, PLC hardware, network access, user password, or certificate is needed.

## Required

CODESYS Development System V3.5 SP22 Patch 5 (the evidence toolchain) with a standard simulation-capable controller template and its standard IEC libraries. Source: [structured_text](structured_text/).

## Create the project

1. Create a new Standard Project in a new local directory. Use a standard simulation-capable controller and Structured Text for PLC_PRG. Do not assign a network address or attach a real device.
2. Under Application add two DUTs named exactly E_RobotState and ST_RobotData. Paste the matching declaration from each export into that editor. Add the enum first because the structure references it.
3. Under Application add four ST POUs of type Function Block: FB_Robot, FB_TaskManager, FB_TrafficManager and FB_BatteryManager. Put each export's declaration through END_VAR in the declaration pane; copy the executable statements below it into the implementation pane. Preserve every declaration block (VAR_INPUT/VAR_OUTPUT/VAR). For DUTs, keep the complete TYPE … END_TYPE.
4. Replace the template PLC_PRG declaration and implementation with the corresponding two parts of PLC_PRG.st. Do not append duplicate headers.
5. In Task Configuration add or verify a cyclic MainTask that calls PLC_PRG. Do not connect physical I/O. For a new reconstruction choose a 100 ms interval for readable observation; that is a reproducible setup choice, not a verified original runtime timing claim. Do not interpret the battery test's explicitly supplied step durations as measured wall-clock time.
6. Build the project and review the build summary. The public reproduction does not require an OPC UA Server, Symbol Set or IEC Symbol Publishing. The private source tree showed those nodes, but no authenticated integration with the Python simulator has been demonstrated.

## Run in the local simulator

1. While logged out, select Online → Simulation and confirm the device appears in italics and Simulation is indicated in the status bar. Do not choose an active hardware communication path.
2. Start Online → Login inside confirmed Simulation mode only. If prompted, confirm loading only the requested Sim application; cancel any actual device, certificate or security prompt. Press Start.
3. Add PLC_PRG.System_Ready and PLC_PRG.PLC_Heartbeat to Watch. Read twice and confirm the heartbeat advances. Inspect PLC_PRG.Fleet_Size (expected 6) and individual Fleet_Data entries. These are virtual robot instances.
4. Add PLC_PRG.M07_Test_Pass (task allocation), PLC_PRG.M08_Test_A through C and M08_Test_Pass (traffic cases), PLC_PRG.M09_Test_A through E and M09_Test_Pass (battery cases), and PLC_PRG.PLC_Engineering_Ready (aggregate). Expected after cyclic execution: TRUE for the passing scenario flags. These are scenario checks, not a proof of general safety or deadlock freedom.
5. Retain the compiler summary and a watch capture showing the simulated target and values. Stop and log out before leaving Simulation. Do not force variables, connect to a network controller, or share any account/device credentials.

For project reconstruction, CODESYS documents [Simulation mode](https://content.helpme-codesys.com/en/CODESYS%20Development%20System/_cds_testing_in_simulation_mode.html). For historical object presence, see [native object tree](validation/native-object-tree.txt). The warehouse backend and visualization operate independently of this PLC demo.

### What the source actually checks

- M07 checks a fixed virtual candidate set. It is not a benchmark of warehouse-scale scheduling.
- M08 includes an edge-swap/vertex-conflict case, a three-robot cycle, and a non-circular chain. The function block detects and counts local conflicts. The independent Python backend models warehouse-level recovery separately.
- M09 checks a 50% to 49% discharge (-1 Wh), a 50% to 51.8% charge, upper/lower clipping, and rejection of zero capacity.
- The IEC battery calculation converts W times seconds to Wh by dividing by 3600, applies efficiency in charging mode, and clamps SOC to [0, 100] percent. Reported stored energy change is recomputed from the clamped SOC.
- PLC_Engineering_Ready also requires Completed_Robots = 6 and Total_Tasks = 6. During initialization, correct logic does not imply this aggregate is already TRUE.
