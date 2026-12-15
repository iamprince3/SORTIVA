# SORTIVA media evidence

All browser captures show the running local Python/Three.js simulator. Warehouse scenery is virtual. Native Excel page renders originate from the generated workbook. Benchmark graphics, if present, are derived from recorded simulation logs. None of these show physical deployment.

## Runtime captures (1920 × 1080)

| Capture | What was observed |
|---|---|
| [01 warehouse exterior](screenshots/01-warehouse-exterior.png) | Exterior view of virtual facility WH-01 |
| [02 door opening](screenshots/02-door-opening.png) | Door-opening transition after operator command |
| [03 interior arrival](screenshots/03-interior-arrival.png) | Interior after the simulated entrance and camera transition |
| [04 first person](screenshots/04-first-person.png) | Walk mode with keyboard guidance visible |
| [05 warehouse overview](screenshots/05-warehouse-overview.png) | Elevated overview of the virtual facility layout |
| [06 receiving](screenshots/06-receiving.png) | Inbound receiving camera in the virtual facility |
| [07 storage](screenshots/07-storage.png) | Storage racks camera in the virtual facility |
| [08 sortation](screenshots/08-sortation.png) | Destination sortation camera in the virtual facility |
| [09 charging](screenshots/09-charging.png) | Charging stations camera in the virtual facility |
| [10 docks](screenshots/10-docks.png) | Loading docks camera in the virtual facility |
| [12 campus overview](screenshots/12-campus-overview.png) | Ten-warehouse conceptual campus map |
| [13 warehouse selection](screenshots/13-warehouse-selection.png) | WH-04 selected through the virtual campus facility selector |
| [14 scenario settings](screenshots/14-scenario-settings.png) | Editable per-facility workload, fleet, dispatch policy, and costs |
| [15 live running](screenshots/15-live-running.png) | Simulation visibly RUNNING; UI state assertion passed before capture |
| [16 amr inspector](screenshots/16-amr-inspector.png) | Selected virtual AMR identity and telemetry in the inspector |
| [17 amr hold](screenshots/17-amr-hold.png) | Individual robot hold; backend state independently confirms held flag |
| [18 amr resume](screenshots/18-amr-resume.png) | Individual virtual robot resumed, with hold flag cleared |
| [19 amr follow](screenshots/19-amr-follow.png) | Follow camera control was invoked; this frame is not by itself proof of tracking during motion. |
| [20 route overlay](screenshots/20-route-overlay.png) | Route workspace and its state legend |
| [21 navigation plan](screenshots/21-navigation-plan.png) | Plan camera positioning in the navigation workspace |
| [22 fleet energy](screenshots/22-fleet-energy.png) | Computed SOC for each virtual robot in the selected facility |
| [24 conveyor work](screenshots/24-conveyor-work.png) | Receiving camera taken during a Python state sample with conveyor items; image is not proof of parcel transfer. |
| [25 storage occupied](screenshots/25-storage-occupied.png) | Storage camera during an inventory-positive Python sample; refer to lifecycle evidence for the software state, not the image alone. |

The [browser QA result](validation/browser-qa.json) had no page errors or HTTP-error responses. The [20-parcel lifecycle run](validation/small-lifecycle-run.json) observed conveyor and storage states and finished with 20/20 dispatched; the visual run did not capture individual charging, sort and dispatch transitions.

## Excel page renders

- [excel energy intelligence](screenshots/excel-energy-intelligence.png)
- [excel executive dashboard](screenshots/excel-executive-dashboard.png)
- [excel financial analysis](screenshots/excel-financial-analysis.png)
- [excel fleet planning](screenshots/excel-fleet-planning.png)
- [excel parcel analytics](screenshots/excel-parcel-analytics.png)
- [excel robot analytics](screenshots/excel-robot-analytics.png)

## Video

See the repository Releases for the downloadable documentary and short demonstrations. Motion clips document the local simulator only; no native CODESYS, supplier or industrial-site recording is implied.

## Animated browser demonstrations

960 × 540 captures rendered at 12 fps from actual UI recordings. Durations depend on the operation. The lifecycle clip shows camera views during the scenario; it is not evidence of every individual parcel transition.

| GIF | Visible interaction | Seconds |
|---|---|---:|
| [campus](gifs/control-campus.gif) | Campus map and virtual facility selection | 9.00 |
| [entrance](gifs/control-entrance.gif) | Closed entrance, door opening and interior transition | 9.00 |
| [lifecycle](gifs/control-lifecycle.gif) | Receiving and storage camera views during the parcel scenario | 7.58 |
| [navigation](gifs/control-navigation.gif) | AMR detail to plan-view transition | 3.75 |
| [robot control](gifs/control-robot-control.gif) | Virtual AMR inspection and hold/resume interaction | 8.16 |
| [running](gifs/control-running.gif) | Run toggle and advancing simulated clock | 9.00 |
| [walk](gifs/control-walk.gif) | First-person warehouse camera traversal | 9.00 |
| [zones](gifs/control-zones.gif) | Overview to receiving-zone camera transition | 9.00 |

## Release video inventory

All eight assets are 1920 × 1080, H.264, 24 fps and silent with on-screen captions. Documentary and showcases combine real footage with clearly framed evidence stills.

| Asset | Duration |
|---|---:|
| Engineering documentary | 5:15 |
| Engineering showcase | 1:00 |
| Product teaser | 0:30 |
| Interactive warehouse walkthrough | 0:45 |
| Robot control | 0:20 |
| Excel analytics (native worksheet renders) | 0:56 |
| Traffic recovery evidence (archived simulator log) | 0:36 |
| Mathematical simulation explainer | 0:36 |

No native CODESYS recording, physical installation footage, or continuous circular-waiting recovery animation is included.
