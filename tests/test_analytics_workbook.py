import io
import unittest
import zipfile
import xml.etree.ElementTree as ET

from fastapi.testclient import TestClient

from backend.campus.model import Campus
from backend.campus.server import create_app, export_rows
from backend.campus.workbook import build_workbook

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}


def sheets(z):
    return {
        node.attrib['name']: ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'))
        for i, node in enumerate(ET.fromstring(z.read('xl/workbook.xml')).findall('.//m:sheet', NS), 1)
    }


def cell(sheet, addr, element='v'):
    node=sheet.find(f'.//m:c[@r="{addr}"]/m:{element}', NS)
    return node.text if node is not None else None


class TestAnalyticsWorkbook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c=Campus(2,3)
        for _ in range(30):
            c.step()
        cls.rows=export_rows(c)
        cls.context=dict(time=c.t, terminal=c.terminal, running=False, policy=c.policy)

    def test_dashboard_reconciles_facility_input(self):
        with zipfile.ZipFile(io.BytesIO(build_workbook(self.rows,self.context))) as z:
            d=sheets(z)['Executive Dashboard']
            facilities=self.rows['Facilities']
            self.assertIsNone(z.testzip())
            for addr,key in [('B6','total'),('B7','received'),('B8','registered'),('B9','dispatched'),('B12','robots')]:
                self.assertEqual(int(cell(d,addr)),sum(row[key] for row in facilities))
            self.assertAlmostEqual(float(cell(d,'B17')),sum(row['charge_grid_wh']+row['process_wh'] for row in facilities)/1000*self.rows['Assumptions'][0]['electricity_inr_kwh'])
            self.assertIn('COUNT(',cell(d,'B17','f'))

    def test_scenario_completion_and_zero_dispatch(self):
        scenarios=[dict(robots=6, policy='NEAREST', parcels=100, dispatched=25,
                        process_wh=100, charge_grid_wh=400, status='HORIZON'),dict(
                        robots=6,policy='FIFO',parcels=100,dispatched=0,
                        process_wh=500,charge_grid_wh=0,status='HORIZON')]
        with zipfile.ZipFile(io.BytesIO(build_workbook(self.rows,self.context,scenarios))) as z:
            sheet=sheets(z)['Scenario Comparison']
            self.assertAlmostEqual(float(cell(sheet,'L6')),0.25)
            self.assertAlmostEqual(float(cell(sheet,'M6')),0.5*self.rows['Assumptions'][0]['electricity_inr_kwh']/25)
            self.assertIsNone(cell(sheet,'M7'))
            self.assertIn('IF(D7>0',cell(sheet,'M7','f'))

    def test_live_export_has_twelve_tabs_and_no_external_links(self):
        with TestClient(create_app()) as client:
            result=client.get('/campus/workbook')
        self.assertEqual(result.status_code,200)
        with zipfile.ZipFile(io.BytesIO(result.content)) as z:
            tab=sheets(z)
            self.assertEqual(len(tab),12)
            self.assertIn('Raw Data', tab)
            self.assertIn('Energy Intelligence',tab)
            self.assertIsNone(cell(tab['Scenario Comparison'],'L6','f'))
            self.assertFalse(any('externalLink' in n or 'vba' in n.lower() for n in z.namelist()))
