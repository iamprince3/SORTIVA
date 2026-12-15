# CODESYS reference implementation

The seven Structured Text files in this directory were extracted from an isolated copy of WarehouseFleet.project using CODESYS V3.5 SP22 Patch 5 scripting. The source project was found alongside the Warehouse-Robotics directory, not inside it.

- PLC_PRG: cyclic six-robot reference demonstration and scenario-test flags.
- E_RobotState / ST_RobotData: robot states and data model.
- FB_Robot: robot lifecycle; FB_TaskManager: candidate selection; FB_TrafficManager: movement conflict handling; FB_BatteryManager: battery/charging decisions.
- The native object tree includes an OPC UA server and symbol set. That does not establish an authenticated PLC-to-Python data path. The Python control room is an independent simulator.
- Raw native project and local sidecar files are excluded from this public snapshot. The binary includes OPC UA configuration and other opaque settings that were not fully cleared for redistribution. You can inspect or manually import the extracted source in a separate CODESYS project.
- No fresh local online simulation or physical PLC test was performed. Source-level scenario flags are not a substitute for recorded simulation results.
