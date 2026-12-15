import unittest
from backend.models.warehouse import Warehouse,battery_step
from backend.algorithms.pathfinding import astar,manhattan
from backend.simulation.engine import FleetSimulation

class CoreTests(unittest.TestCase):
    def test_dimensions(self): self.assertEqual((Warehouse().width,Warehouse().height),(40,30))
    def test_racks(self): self.assertEqual(len(Warehouse().racks),24)
    def test_obstacles(self): self.assertEqual(len(Warehouse().obstacles),144)
    def test_stations_free(self):
        w=Warehouse(); self.assertTrue(all(w.free(p) for p in w.loading+w.dispatch+w.chargers+w.starts))
    def test_boundary(self): self.assertFalse(Warehouse().free((-1,0)))
    def test_blocked(self): self.assertFalse(Warehouse().free((5,5)))
    def test_discharge(self): self.assertAlmostEqual(battery_step(50,60,60)[0],49)
    def test_charge(self): self.assertAlmostEqual(battery_step(50,120,60,charging=True)[0],51.8)
    def test_upper(self): self.assertEqual(battery_step(99,120,600,charging=True)[0],100)
    def test_lower(self): self.assertEqual(battery_step(1,60,600)[0],0)
    def test_invalid(self):
        with self.assertRaises(ValueError): battery_step(50,60,60,0)
    def test_nan(self):
        with self.assertRaises(ValueError): battery_step(float('nan'),60,60)
    def test_path(self):
        w=Warehouse(); p=astar(w,(2,3),(37,3)); self.assertEqual(len(p)-1,35)
    def test_detour(self):
        w=Warehouse(); p=astar(w,(4,5),(7,5)); self.assertGreater(len(p)-1,3); self.assertTrue(all(w.free(q) for q in p)); self.assertTrue(all(manhattan(a,b)==1 for a,b in zip(p,p[1:])))
    def test_unreachable(self): self.assertIsNone(astar(Warehouse(),(2,3),(5,5)))
    def test_same_cell(self): self.assertEqual(astar(Warehouse(),(2,3),(2,3)),[(2,3)])
    def test_fleet(self): self.assertEqual(len(FleetSimulation().robots),6)
    def test_low_soc(self):
        s=FleetSimulation(job_count=1); s.robots[0].soc=15; s.step(); self.assertIsNone(s.robots[0].job); self.assertIsNotNone(s.robots[0].charger)
    def test_charge_at_station(self):
        s=FleetSimulation(job_count=0); r=s.robots[0]; r.cell=s.world.chargers[0]; r.soc=25; s.step(); self.assertGreater(r.soc,25)
    def test_invariants(self):
        s=FleetSimulation(job_count=4)
        for _ in range(100):
            old={r.id:r.cell for r in s.robots}; s.step(); self.assertEqual(len({r.cell for r in s.robots}),6); self.assertTrue(all(0<=r.soc<=100 and manhattan(old[r.id],r.cell)<=1 for r in s.robots))
    def test_completion(self):
        s=FleetSimulation(job_count=1)
        for _ in range(100): s.step()
        self.assertEqual(s.snapshot()['metrics']['completed'],1)
    def test_full_workload(self):
        s=FleetSimulation()
        for _ in range(600):
            s.step()
            if all(j.state=='DONE' for j in s.jobs): break
        self.assertEqual(s.snapshot()['metrics']['completed'],12)
        self.assertEqual(s.stall_ticks,0)
    def test_determinism(self):
        a,b=FleetSimulation(job_count=2),FleetSimulation(job_count=2)
        for _ in range(20): a.step(); b.step()
        self.assertEqual(a.snapshot(),b.snapshot())

if __name__=='__main__': unittest.main()
