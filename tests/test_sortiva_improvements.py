import io, unittest, zipfile
from xml.etree import ElementTree as ET
from fastapi.testclient import TestClient
from backend.campus.model import Facility, Campus, STEP_S, CHARGERS, free
from backend.campus.server import create_app, export_rows
from backend.campus.workbook import build_workbook

class ImprovementTests(unittest.TestCase):
    def cycle(self):
        f=Facility(1,2,1);a,b=f.robots
        a.cell=(12,4);b.cell=(13,4);a.goal=b.cell;b.goal=a.cell;a.home=a.goal;b.home=b.goal
        a.state=b.state='PARK';a.wait_steps=b.wait_steps=4
        f.inbound.clear();return f,a,b
    def test_goal_swap_recovery(self):
        f,a,b=self.cycle();original={a.cell,b.cell};f.step()
        self.assertEqual(f.recovery_count,1)
        self.assertEqual(len({a.cell,b.cell}),2)
        self.assertTrue(all(free(r.cell) for r in f.robots))
        self.assertTrue(any(r.cell not in original for r in f.robots))
        for _ in range(10):f.step()
        self.assertEqual(a.state,'IDLE');self.assertEqual(b.state,'IDLE')
    def test_held_robot_not_relocated(self):
        f,a,b=self.cycle();a.held=True;old=a.cell
        for _ in range(10):f.step()
        self.assertEqual(a.cell,old);self.assertEqual(a.yields,0)
    def test_charger_reserved_while_charging(self):
        f=Facility(1,2,1);a,b=f.robots;a.state='CHARGING';a.cell=CHARGERS[0];a.goal=None;a.soc=50;b.soc=10
        f.assign();self.assertEqual(b.state,'TO_CHARGE');self.assertNotEqual(b.goal,a.cell)
    def test_low_energy_admission(self):
        f=Facility(1,1,1);r=f.robots[0];p=next(iter(f.parcels.values()));r.soc=26
        self.assertGreater(f.required_wh(r,(5,3),(47,24),p.mass_kg),0)
        # Force a synthetic energy budget below required reserve.
        r.soc=1;p.stage='READY';f.ready.append(p);f.inbound.clear();f.assign()
        self.assertIsNone(r.parcel);self.assertEqual(len(f.ready),1);self.assertEqual(r.state,'TO_CHARGE')
    def test_sensor_items_match_queue(self):
        f=Facility(1,2,8)
        for _ in range(10):
            f.step();s=f.snapshot();self.assertEqual(len(s['conveyor_items']),s['sensors']['conveyor']);self.assertTrue(all(0<=x['progress']<=1 for x in s['conveyor_items']))
    def test_workbook_current_snapshot(self):
        c=Campus(2,3);c.step();rows=export_rows(c);payload=build_workbook(rows,dict(time=c.t,terminal=None,running=False,policy=c.policy))
        with zipfile.ZipFile(io.BytesIO(payload)) as z:
            ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'};doc=ET.fromstring(z.read('xl/workbook.xml'))
            names={x.attrib['name'] for x in doc.findall('.//m:sheet',ns)};self.assertIn('Executive Dashboard',names);self.assertIn('Recovery Events',names);self.assertIn('Parcel Analytics',names)
            sh=ET.fromstring(z.read('xl/worksheets/sheet1.xml'));formulas={c.attrib['r']:c.find('m:f',ns).text for c in sh.findall('.//m:c',ns) if c.find('m:f',ns) is not None};self.assertIn('B15+B16',formulas['B17']);self.assertIn('B12',formulas['B18'])
    def test_workbook_endpoint(self):
        with TestClient(create_app()) as c:
            c.post('/campus/configure',json={'robots':2,'parcels':3});c.post('/campus/step',json={});r=c.get('/campus/workbook');self.assertEqual(r.status_code,200);self.assertEqual(r.headers['cache-control'],'no-store');self.assertTrue(zipfile.is_zipfile(io.BytesIO(r.content)))
if __name__=='__main__':unittest.main()
