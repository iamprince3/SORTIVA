import io, zipfile, unittest, csv
from fastapi.testclient import TestClient
from backend.campus.model import *
from backend.campus.server import create_app, export_rows, raw_zip
class CampusTests(unittest.TestCase):
    def test_land(self):
        self.assertEqual(SITE_FT,108900000);self.assertEqual(len(Campus().facilities),10)
        self.assertEqual(WIDTH*CELL_M,304.8);self.assertEqual(HEIGHT*CELL_M,152.4)
    def test_geometry(self):
        self.assertEqual(len(RACKS),36);self.assertEqual(len(SLOTS),144)
        self.assertTrue(all(free(x) for x in (*SLOTS,*CHARGERS,*PARK,*INBOUND,*SORT)))
        self.assertEqual(len(set(PARK)),len(PARK))
    def test_scale(self):
        c=Campus(30,500);self.assertEqual(sum(len(f.robots) for f in c.facilities),300);self.assertEqual(sum(len(f.parcels) for f in c.facilities),5000)
        self.assertEqual(len({r.id for f in c.facilities for r in f.robots}),300)
    def test_lifecycle_and_mass(self):
        f=Facility(1,10,40);history={}
        for _ in range(5000):
            f.step()
            for p in f.parcels.values():
                self.assertGreaterEqual(STAGES.index(p.stage),history.get(p.id,0));history[p.id]=STAGES.index(p.stage)
            if f.stats()['dispatched']==40:break
        self.assertEqual(f.stats()['dispatched'],40);self.assertEqual(len(f.slots),0)
        self.assertEqual(sum(r.picks for r in f.robots),80);self.assertEqual(sum(r.deliveries for r in f.robots),80)
        self.assertEqual(sum(r.picked_kg for r in f.robots),2*sum(p.mass_kg for p in f.parcels.values()))
        for p in f.parcels.values():self.assertLessEqual(p.arrival_s,p.registered_s);self.assertLess(p.registered_s,p.stored_s);self.assertLess(p.stored_s,p.dispatched_s)
    def test_hold(self):
        f=Facility(1,10,40);r=f.robots[0];r.held=True;cell=r.cell
        for _ in range(20):f.step()
        self.assertEqual(r.cell,cell);self.assertEqual(r.hold_s,100);self.assertEqual(r.picks,0);r.held=False
        for _ in range(50):f.step()
        self.assertNotEqual(r.cell,cell)
    def test_charging(self):
        f=Facility(1,1,1);r=f.robots[0];r.soc=10;r.cell=CHARGERS[0];r.state='CHARGING'
        f.step();self.assertGreater(r.soc,10);self.assertGreater(r.grid_wh,0);self.assertAlmostEqual(r.grid_wh*f.a.efficiency,(r.soc-10)*f.a.capacity_wh/100,places=8)
    def test_exclusive_occupancy(self):
        f=Facility(1,30,200)
        for _ in range(1000):
            prev={r.id:r.cell for r in f.robots};f.step();self.assertEqual(len({r.cell for r in f.robots}),30)
            for r in f.robots:
                self.assertTrue(free(r.cell));self.assertLessEqual(sum(abs(x-y) for x,y in zip(prev[r.id],r.cell)),1);self.assertGreaterEqual(r.soc,0)
                if r.cell!=prev[r.id]:self.assertNotIn(r.cell,{v for k,v in prev.items() if k!=r.id})
    def test_payload_energy(self):
        a=Assumptions();self.assertGreater(a.move_w+20*a.payload_w_per_kg,a.move_w+3*a.payload_w_per_kg)
    def test_export(self):
        c=Campus(10,12);rows=export_rows(c);self.assertEqual(len(rows['Facilities']),10);self.assertEqual(len(rows['Robots']),100);self.assertEqual(len(rows['Parcels']),120)
        with zipfile.ZipFile(io.BytesIO(raw_zip(c))) as z:self.assertIn('Parcels.csv',z.namelist());self.assertEqual(len(list(csv.DictReader(io.StringIO(z.read('Parcels.csv').decode('utf-8-sig'))))),120)
    def test_api(self):
        with TestClient(create_app()) as c:
            self.assertEqual(c.get('/campus/state').json()['selected'],1)
            self.assertEqual(c.post('/campus/select',json={'facility':10}).json()['facility']['id'],'WH-10')
            self.assertTrue(c.post('/campus/door',json={'open':True}).json()['facility']['door_open'])
            r=c.post('/campus/hold',json={'robot':'WH-10-AMR-01','held':True}).json()['facility']['fleet'][0];self.assertTrue(r['held'])
            self.assertEqual(c.post('/campus/step',json={}).json()['time'],5)
            self.assertEqual(c.post('/campus/configure',json={'robots':31}).status_code,422)
            s=c.post('/campus/configure',json={'robots':20,'parcels':50,'policy':'NEAREST'}).json();self.assertEqual(s['facility']['robots'],20);self.assertEqual(s['time'],0)
            self.assertEqual(c.get('/campus/export').status_code,200)
            with c.websocket_connect('/campus/stream') as w:self.assertEqual(w.receive_json()['selected'],10)
    def test_horizon(self):
        c=Campus(1,1);c.t=86395;c.step();self.assertEqual(c.terminal,'HORIZON REACHED');t=c.t;c.step();self.assertEqual(c.t,t)
if __name__=='__main__':unittest.main()
