# Engineering diagrams

These are source-grounded schematic views. The PLC hierarchy shows the staged Structured Text declaration and object tree; this is not a native runtime trace. The space-time reference is not the live campus controller.

## System architecture

```mermaid
flowchart LR
Browser --> API --> Campus --> Facility
API --> CSVZIP
API --> XLSX
```

## Campus

```mermaid
flowchart TB
Campus --> W01 & W02 & W03 & W04 & W05 & W06 & W07 & W08 & W09 & W10
```

## PLC supervisory boundary

```mermaid
flowchart LR
PLC[Separate native reference] -. No authenticated bridge verified .- Campus[Python campus]
```

## PLC function blocks

```mermaid
flowchart TD
MainTask --> PLC_PRG
PLC_PRG --> Fleet[Six FB_Robot instances] & Tasks[FB_TaskManager] & Traffic[Three FB_TrafficManager instances] & Battery[Five FB_BatteryManager instances]
Fleet --> RobotData[ST_RobotData and E_RobotState]
```

## Robot states

```mermaid
stateDiagram-v2
IDLE --> TaskMotion
TaskMotion --> IDLE: assignment finished
IDLE --> TO_CHARGE
TO_CHARGE --> CHARGING
CHARGING --> IDLE
TaskMotion --> DEPLETED
```

## Parcel lifecycle

```mermaid
flowchart LR
Arrival --> Registration --> Conveyor --> Storage --> Sort --> Dispatch
```

## Task allocation

```mermaid
flowchart TD
Queue --> Policy{FIFO or NEAREST}
Policy --> Admission[Energy admission]
Admission --> Assignment
```

## Navigation

```mermaid
flowchart LR
Grid --> Distances[Distance field] --> Route
Route --> Blocked{Blocked?}
Blocked -->|Yes| Detour[Occupancy-aware detour]
```

## Reservation distinction

```mermaid
flowchart TD
Campus[Live start cell and next cell exclusion] -. Different engine .- Earlier[Earlier space-time reservations]
```

## Circular wait

```mermaid
flowchart LR
R1[Robot 1] -->|wants goal held by| R2[Robot 2]
R2 -->|wants goal held by| R1
```

## Recovery

```mermaid
flowchart LR
WaitGraph --> Cycle --> FindFreeCell --> PreserveTask
```

## Battery

```mermaid
flowchart LR
Grid --> Charger --> Battery --> Movement & Standby
```

## Charger allocation

```mermaid
flowchart LR
Request --> ExcludeReserved --> NearestAvailable --> Charge
```

## Storage

```mermaid
flowchart LR
Reserve --> Deliver --> Occupied --> Retrieve --> Free
```

## Dispatch

```mermaid
flowchart LR
Storage --> DestinationSort --> DispatchQueue --> FinalExit
```

## Python state

```mermaid
flowchart LR
Timer --> Campus --> Facility --> Snapshot
```

## API and WebSocket

```mermaid
flowchart LR
Browser -->|POST controls| Server
Browser <-->|WebSocket snapshots| Server
```

## Three.js view

```mermaid
flowchart LR
Geometry --> Scene
Snapshot --> RobotMeshes --> Scene
Pointer --> Raycast --> Inspector
```

## Logical records (not a SQLite schema)

```mermaid
erDiagram
CAMPUS ||--|{ FACILITY : owns
FACILITY ||--o{ ROBOT : contains
FACILITY ||--o{ PARCEL : processes
FACILITY ||--o{ RECOVERY_EVENT : logs
```

## Excel

```mermaid
flowchart LR
Snapshot --> RawRows --> Workbook --> Operations & FleetPlanning
```


