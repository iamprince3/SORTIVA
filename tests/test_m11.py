import unittest
from backend.models.warehouse import Warehouse
from backend.algorithms.reservation import distance_field, reserve_path, space_time_path
from backend.simulation.strategies import FIFOComparison, ReservedFleet
from backend.algorithms.pathfinding import manhattan

class M11Tests(unittest.TestCase):
    def setUp(self): self.w=Warehouse()
    def test_field(self): self.assertEqual(distance_field(self.w,(37,3))[(2,3)],35)
    def test_field_blocked(self): self.assertEqual(distance_field(self.w,(5,5)),{})
    def test_horizon(self):
        p=space_time_path(self.w,(2,3),(37,3),6,set(),set())
        self.assertEqual(len(p),7); self.assertEqual(p[-1],(8,3))
    def test_vertex(self):
        p=space_time_path(self.w,(2,3),(8,3),6,{(1,(3,3))},set())
        self.assertNotEqual(p[1],(3,3))
    def test_reverse_edge(self):
        p=space_time_path(self.w,(2,3),(8,3),6,set(),{(1,(3,3),(2,3))})
        self.assertNotEqual(p[1],(3,3))
    def test_invalid(self): self.assertIsNone(space_time_path(self.w,(2,3),(5,5),6,set(),set()))
    def test_no_path(self):
        v={(1,p) for p in (*self.w.neighbors((2,3)),(2,3))}
        self.assertIsNone(space_time_path(self.w,(2,3),(8,3),6,v,set()))
    def test_reserve(self):
        v,e=set(),set(); reserve_path([(2,3),(3,3)],v,e)
        self.assertIn((1,(3,3)),v); self.assertIn((1,(2,3),(3,3)),e)
    def test_fifo(self):
        s=FIFOComparison(job_count=1); s.step(); self.assertEqual(s.jobs[0].robot,1)
    def test_reserved_invariants(self):
        s=ReservedFleet(job_count=4)
        for _ in range(120):
            old={r.id:r.cell for r in s.robots}; s.step()
            self.assertEqual(len({r.cell for r in s.robots}),6)
            self.assertTrue(all(manhattan(old[r.id],r.cell)<=1 and s.world.free(r.cell) for r in s.robots))
            for t in range(s.horizon+1):
                self.assertEqual(len({p[t] for p in s.planned_paths.values()}),6)
    def test_completion(self):
        s=ReservedFleet(job_count=2)
        for _ in range(200):
            s.step()
            if all(j.state=='DONE' for j in s.jobs): break
        self.assertEqual(sum(j.state=='DONE' for j in s.jobs),2)
