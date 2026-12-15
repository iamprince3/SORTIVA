import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from backend.api.industrial import CLASSES, create_industrial_app, mass
from run_m11 import STRATEGIES

class IndustrialTests(unittest.TestCase):
    def test_baseline_equivalence(self):
        for name,base in STRATEGIES.items():
            a=base(job_count=12); b=CLASSES[name](job_count=12)
            for _ in range(250):
                a.step(); b.step()
                if all(j.state=='DONE' for j in a.jobs): break
            self.assertEqual(a.time_s,b.time_s)
            self.assertEqual(a.snapshot()['metrics'],{k:v for k,v in b.snapshot()['metrics'].items() if k not in ('delivered_kg','held_count')})
            self.assertEqual(b.snapshot()['metrics']['completed'],12)
    def test_individual_hold_resume(self):
        for name,cls in CLASSES.items():
            s=cls(job_count=12); s.step(); r=s.robots[0]; cell=r.cell; task=r.job
            s.held.add(1); distance=r.distance_m
            other_dist=sum(q.distance_m for q in s.robots[1:])
            for _ in range(8): s.step()
            self.assertEqual(r.cell,cell); self.assertEqual(r.distance_m,distance); self.assertEqual(r.job,task)
            self.assertGreater(sum(q.distance_m for q in s.robots[1:]),other_dist)
            self.assertEqual(len({q.cell for q in s.robots}),6)
            s.held.remove(1)
            for _ in range(40): s.step()
            self.assertGreater(r.distance_m,distance)
    def test_hold_idle_no_assignment(self):
        for cls in CLASSES.values():
            s=cls(job_count=12); s.held.add(1); s.step()
            self.assertIsNone(s.robots[0].job); self.assertEqual(s.robots[0].state,'IDLE')
    def test_held_charging_no_charge(self):
        s=CLASSES['S03_RESERVATION'](job_count=1); r=s.robots[0]; r.cell=s.world.chargers[0]; r.charger=r.cell;r.state='CHARGING';r.soc=50
        s.held.add(1);s.step();self.assertLess(r.soc,50);self.assertEqual(r.state,'CHARGING');s.held.clear();before=r.soc;s.step();self.assertGreater(r.soc,before)
    def test_mass_accounting(self):
        s=CLASSES['S03_RESERVATION'](job_count=12)
        for _ in range(250):
            s.step(); snap=s.snapshot()
            self.assertEqual(sum(r['payload_kg'] for r in snap['robots']),sum(j['mass_kg'] for j in snap['jobs'] if j['state']=='CARRYING'))
            if snap['metrics']['completed']==12: break
        self.assertEqual(snap['metrics']['delivered_kg'],sum(mass(i) for i in range(1,13)))
        self.assertEqual(sum(r['delivered_kg'] for r in snap['robots']),snap['metrics']['delivered_kg'])
    def test_api_and_reset(self):
        with tempfile.TemporaryDirectory() as t, TestClient(create_industrial_app(Path(t)/'runs.sqlite')) as c:
            self.assertEqual(c.get('/api/world').json()['width'],40)
            self.assertEqual(c.get('/api/state').json()['data_class'],'SYNTHETIC_SIMULATION')
            self.assertEqual(c.post('/api/robots/9/hold',json={'held':True}).status_code,404)
            result=c.post('/api/robots/1/hold',json={'held':True}).json(); self.assertTrue(result['robots'][0]['held'])
            result=c.post('/api/step',json={}).json();self.assertTrue(result['robots'][0]['held']); self.assertEqual(result['robots'][0]['cell'],[2,2])
            self.assertFalse(c.post('/api/robots/1/hold',json={'held':False}).json()['robots'][0]['held'])
            self.assertEqual(c.post('/api/reset',json={'strategy':'S01_FIFO','jobs':6}).json()['strategy'],'S01_FIFO')
            self.assertTrue(all(not r['held'] for r in c.get('/api/state').json()['robots']))
            self.assertTrue(c.get('/api/history').json())
            with c.websocket_connect('/ws') as ws: self.assertEqual(ws.receive_json()['project'],'SORTIVA')
