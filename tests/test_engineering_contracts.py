"""Focused API, orchestration, parcel and energy contract tests for SORTIVA."""
import csv
import io
import math
import unittest
import zipfile
from fastapi.testclient import TestClient
from backend.campus.model import (
    Assumptions, Campus, Facility, CHARGERS, INBOUND, OBSTACLES,
    PARK, SLOTS, STEP_S, STAGES, detour, field_to, free, route,
)
from backend.campus.server import create_app, export_rows, raw_zip


class RoutingContracts(unittest.TestCase):
    def test_route_without_goal_is_stationary(self):
        self.assertEqual(route(PARK[0], None), [PARK[0]])

    def test_route_at_goal_is_stationary(self):
        self.assertEqual(route(PARK[0], PARK[0]), [PARK[0]])

    def test_route_preview_has_bounded_length(self):
        self.assertEqual(len(route(PARK[0], INBOUND[0], 2)), 3)

    def test_route_rejects_obstacle_goal(self):
        self.assertEqual(route(PARK[0], min(OBSTACLES)), [PARK[0]])

    def test_route_rejects_out_of_bounds_start(self):
        self.assertEqual(route((-1, 0), PARK[0]), [(-1, 0)])

    def test_detour_rejects_invalid_endpoint(self):
        self.assertIsNone(detour(PARK[0], (60, 0), set()))

    def test_detour_without_alternative_returns_none(self):
        self.assertIsNone(detour((0, 0), (2, 2), {(1, 0), (0, 1)}))

    def test_detour_never_crosses_reserved_cell(self):
        path = detour((0, 0), (3, 0), {(1, 0)})
        self.assertTrue(path and (1, 0) not in path and all(free(x) for x in path))

    def test_unconstrained_detour_matches_shortest_distance(self):
        path = detour(PARK[-1], INBOUND[0], set())
        self.assertEqual(len(path)-1, field_to(INBOUND[0])[PARK[-1]])


class BatteryContracts(unittest.TestCase):
    def test_reject_zero_capacity(self):
        with self.assertRaises(ValueError): Assumptions(capacity_wh=0)

    def test_reject_invalid_efficiency(self):
        with self.assertRaises(ValueError): Assumptions(efficiency=1.1)

    def test_reject_nonfinite_tariff(self):
        with self.assertRaises(ValueError): Assumptions(electricity_inr_kwh=math.inf)

    def test_reject_negative_power(self):
        with self.assertRaises(ValueError): Assumptions(move_w=-1)

    def test_idle_load_applies_joules_to_wh_conversion(self):
        f=Facility(1,1,1); r=f.robots[0]; f.step()
        self.assertAlmostEqual(r.energy_wh,f.a.idle_w*STEP_S/3600)

    def test_exact_topoff_preserves_battery_energy(self):
        f=Facility(1,1,1); r=f.robots[0]
        r.cell=CHARGERS[0]; r.state='CHARGING'; r.soc=99.9992
        before=r.soc
        f.step()
        self.assertEqual(r.soc,100)
        self.assertAlmostEqual((r.soc-before)*f.a.capacity_wh/100,r.grid_wh*f.a.efficiency,places=10)
        f=Facility(1,1,1,a=Assumptions(charger_w=.36)); r=f.robots[0]
        r.cell=CHARGERS[0]; r.state='CHARGING'; r.soc=99.9992
        before=r.soc; f.step()
        self.assertLess(r.soc,100)
        self.assertEqual(r.state,'CHARGING')
        self.assertAlmostEqual((r.soc-before)*f.a.capacity_wh/100,r.grid_wh*f.a.efficiency,places=10)

    def test_low_energy_cannot_make_a_move(self):
        f=Facility(1,1,1); r=f.robots[0]; before=r.cell
        r.soc=.000001; f.step()
        self.assertEqual(r.cell,before)
        self.assertEqual(r.state,'DEPLETED')

    def test_motion_reserves_energy_to_reach_a_charger(self):
        f=Facility(1,1,1); r=f.robots[0]
        self.assertGreater(f.required_wh(r,INBOUND[0],SLOTS[0],10),.1*f.a.capacity_wh)


class ParcelContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f=cls.f=Facility(1,8,100);cls.stage_checks=0
        for _ in range(6000):
            f.step()
            if f.t%100==0:
                cargo={r.parcel for r in f.robots if r.cargo}
                assert len(cargo)==sum(r.cargo for r in f.robots)
                assert sum(r.picked_kg-r.delivered_kg for r in f.robots)==sum(f.parcels[p].mass_kg for p in cargo)
                assert sum(f.stats()['stages'].values())==len(f.parcels)
                cls.stage_checks+=1
            if f.dispatched_count==100: break

    def test_all_work_completes(self):
        self.assertEqual(self.f.dispatched_count,100)

    def test_dispatch_counter_agrees_with_parcel_records(self):
        self.assertEqual(self.f.dispatched_count,sum(p.dispatched_s is not None for p in self.f.parcels.values()))

    def test_dispatch_timestamps_not_in_future(self):
        self.assertTrue(all(p.dispatched_s<=self.f.t for p in self.f.parcels.values()))

    def test_retrieval_and_final_transfer_have_robot_attribution(self):
        self.assertTrue(all(p.inbound_robot and p.outbound_robot for p in self.f.parcels.values()))

    def test_two_transfer_legs_conserve_mass(self):
        expected=2*sum(p.mass_kg for p in self.f.parcels.values())
        self.assertEqual(sum(r.delivered_kg for r in self.f.robots),expected)

    def test_no_stored_or_reserved_parcels_at_terminal(self):
        self.assertFalse(self.f.slots or self.f.sort_ready or self.f.queues['STORED'])

    def test_mass_and_partition_sampled_during_run(self):
        self.assertGreater(self.stage_checks,20)

    def test_energy_balances_for_each_robot(self):
        f=self.f
        for r in f.robots:
            with self.subTest(r=r.id):
                self.assertAlmostEqual(f.a.capacity_wh-r.energy_wh+r.grid_wh*f.a.efficiency,r.soc*f.a.capacity_wh/100,places=6)


class CampusContracts(unittest.TestCase):
    def test_facility_hold_does_not_change_another_facility(self):
        c=Campus(1,1); one,two=c.facilities[:2]
        one.robots[0].held=True
        for _ in range(12): c.step()
        self.assertGreater(one.robots[0].hold_s,0)
        self.assertEqual(two.robots[0].hold_s,0)

    def test_parcel_ids_are_unique_across_facilities(self):
        c=Campus(1,20); unique={p.id for f in c.facilities for p in f.parcels.values()}
        self.assertEqual(len(unique),200)

    def test_campus_terminal_stops_clock_after_completion(self):
        c=Campus(1,1)
        for _ in range(1000):
            if c.terminal:break
            c.step()
        self.assertEqual(c.terminal,'COMPLETE')
        t=c.t;c.step();self.assertEqual(c.t,t)

    def test_raw_exports_match_detached_rows(self):
        c=Campus(2,7); rows=export_rows(c)
        with zipfile.ZipFile(io.BytesIO(raw_zip(c))) as z:
            self.assertIsNone(z.testzip())
            for sheet in ('Facilities','Robots','Parcels','Assumptions'):
                tab=list(csv.DictReader(io.StringIO(z.read(sheet+'.csv').decode('utf-8-sig'))))
                self.assertEqual(len(tab),len(rows[sheet]))
        self.assertEqual(sum(int(p['mass_kg']) for p in rows['Parcels']),sum(p.mass_kg for f in c.facilities for p in f.parcels.values()))


class APIContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=TestClient(create_app())

    def setUp(self):
        self.assertEqual(self.client.post('/campus/configure',json={'robots':2,'parcels':5}).status_code,200)

    def test_invalid_policy_is_rejected(self):
        self.assertEqual(self.client.post('/campus/configure',json={'policy':'RANDOM'}).status_code,400)

    def test_invalid_facility_does_not_change_selection(self):
        before=self.client.get('/campus/state').json()['selected']
        self.assertEqual(self.client.post('/campus/select',json={'facility':11}).status_code,422)
        self.assertEqual(self.client.get('/campus/state').json()['selected'],before)

    def test_unknown_robot_is_not_silently_ignored(self):
        self.assertEqual(self.client.post('/campus/hold',json={'robot':'WH-99-AMR-01','held':True}).status_code,404)

    def test_speed_cannot_be_zero(self):
        self.assertEqual(self.client.post('/campus/speed',json={'speed':0}).status_code,422)

    def test_workload_cannot_exceed_configured_limit(self):
        self.assertEqual(self.client.post('/campus/configure',json={'parcels':2001}).status_code,422)

    def test_step_while_running_is_rejected(self):
        self.client.post('/campus/run')
        self.assertEqual(self.client.post('/campus/step').status_code,409)
        self.assertFalse(self.client.post('/campus/pause').json()['running'])

    def test_pause_and_step_advances_one_tick(self):
        self.client.post('/campus/pause');before=self.client.get('/campus/state').json()['time']
        self.assertEqual(self.client.post('/campus/step').json()['time'],before+STEP_S)

    def test_reconnect_receives_latest_selected_facility(self):
        self.client.post('/campus/select',json={'facility':4})
        with self.client.websocket_connect('/campus/stream') as ws:
            self.assertEqual(ws.receive_json()['facility']['id'],'WH-04')
        self.client.post('/campus/select',json={'facility':7})
        with self.client.websocket_connect('/campus/stream') as ws:
            self.assertEqual(ws.receive_json()['facility']['id'],'WH-07')

    def test_hold_persists_in_server_model_across_manual_steps(self):
        self.client.post('/campus/select',json={'facility':1})
        robot='WH-01-AMR-01'
        before=self.client.post('/campus/hold',json={'robot':robot,'held':True}).json()['facility']['fleet'][0]
        self.client.post('/campus/step')
        after=self.client.get('/campus/state').json()['facility']['fleet'][0]
        self.assertTrue(after['held'])
        self.assertEqual(after['cell'],before['cell'])
        self.assertEqual(after['hold_s'],before['hold_s']+STEP_S)
        self.assertFalse(self.client.post('/campus/hold',json={'robot':robot,'held':False}).json()['facility']['fleet'][0]['held'])

    def test_workbook_response_is_current_and_not_cacheable(self):
        response=self.client.get('/campus/workbook')
        self.assertEqual(response.headers.get('cache-control'),'no-store')
        with zipfile.ZipFile(io.BytesIO(response.content)) as z:self.assertIn('xl/workbook.xml',z.namelist())
    def test_lane_queue_samples_are_bounded_but_counts_are_exact(self):
        f=Facility(1,1,25)
        candidates=[p for p in f.parcels.values()][:13]
        for p in candidates:
            f.inbound.remove(p);p.destination=2;f.change(p,'SORTING',10)
        snap=f.snapshot()
        self.assertEqual(snap['queue_lane_counts']['sorting'],[0,0,13,0,0,0])
        self.assertEqual(len(snap['sorting_items']),10)
        self.assertTrue(all(x['lane']==2 and x['progress']==0 for x in snap['sorting_items']))
        self.assertEqual(snap['dispatch_items'],[])
