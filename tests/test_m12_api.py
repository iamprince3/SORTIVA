import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from backend.api.dashboard import create_app

class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.client=TestClient(create_app(Path(self.tmp.name)/'test.sqlite'))
        self.client.__enter__()
    def tearDown(self):
        self.client.__exit__(None,None,None)
        self.tmp.cleanup()
    def test_world(self):
        w=self.client.get('/api/world').json()
        self.assertEqual((w['width'],w['height'],len(w['racks']),len(w['starts'])),(40,30,24,6))
    def test_initial_state(self):
        s=self.client.get('/api/state').json()
        self.assertEqual(s['status'],'PAUSED'); self.assertEqual(s['time_s'],0)
        self.assertFalse(s['opcua_connected']); self.assertEqual(len(s['robots']),6)
    def test_step(self):
        s=self.client.post('/api/step').json()
        self.assertEqual(s['time_s'],1); self.assertEqual(len({tuple(r['cell']) for r in s['robots']}),6)
    def test_reset(self):
        s=self.client.post('/api/reset',json={'jobs':18,'first_soc':25,'strategy':'S01_FIFO'}).json()
        self.assertEqual(s['metrics']['total'],18); self.assertEqual(s['robots'][0]['soc'],25)
        self.assertEqual(s['strategy'],'S01_FIFO')
    def test_invalid_reset(self):
        for req in ({'strategy':'bad'},{'jobs':0},{'first_soc':-1}):
            self.assertEqual(self.client.post('/api/reset',json=req).status_code,422)
    def test_controls(self):
        self.assertEqual(self.client.post('/api/start').json()['status'],'RUNNING')
        self.assertEqual(self.client.post('/api/step').status_code,409)
        self.assertEqual(self.client.post('/api/pause').json()['status'],'PAUSED')
        self.assertEqual(self.client.post('/api/speed',json={'speed':20}).json()['speed'],20)
        self.assertEqual(self.client.post('/api/speed',json={'speed':0}).status_code,422)
    def test_history(self):
        self.client.post('/api/step');self.client.post('/api/reset',json={})
        h=self.client.get('/api/history').json()
        self.assertEqual(len(h),2); self.assertTrue(any(r['time_s']==1 for r in h))
    def test_ws(self):
        with self.client.websocket_connect('/ws') as ws:
            s=ws.receive_json();self.assertEqual(s['time_s'],0)
    def test_completion(self):
        self.client.post('/api/reset',json={'jobs':1})
        for _ in range(200):
            s=self.client.post('/api/step').json()
            if s['status']=='COMPLETE':break
        self.assertEqual(s['metrics']['completed'],1);self.assertEqual(s['status'],'COMPLETE')
        self.assertEqual(self.client.post('/api/start').status_code,409)
