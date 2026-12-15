from pathlib import Path
import csv,json,io,zipfile,xml.etree.ElementTree as ET
from backend.campus.model import Campus
from backend.campus.server import export_rows
from backend.campus.workbook import build_workbook
c=Campus(10,200,'NEAREST')
while not c.terminal: c.step()
r=export_rows(c)
assert sum(f['dispatched'] for f in r['Facilities']) == 2000
out=Path('excel')
out.mkdir(parents=True,exist_ok=True)
paths=[Path('benchmarks/enhancement/fleet_sweep.csv'),Path('benchmarks/campus/Capacity_Experiments.csv')]
source=next(path for path in paths if path.is_file())
scenarios=[]
with source.open(encoding='utf-8-sig',newline='') as fh:
 for row in csv.DictReader(fh):
  aliases={'simulated_s':'elapsed_simulated_s','throughput_h':'throughput_per_active_hour','robot_wh':'robot_battery_wh','process_wh':'process_grid_wh','charge_grid_wh':'charging_grid_wh'}
  nums=('robots','parcels','dispatched','simulated_s','throughput_h','waiting_robot_s','robot_wh','process_wh','charge_grid_wh')
  parsed={k:float(row.get(k,row.get(aliases.get(k,'')))) for k in nums}
  scenarios.append(dict(parsed,policy=row['policy'],status=row['status']))
b=build_workbook(r,dict(terminal=c.terminal,running=False,time=c.t,policy='NEAREST'),scenarios)
ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(io.BytesIO(b)) as z:
 assert z.testzip() is None
 assert not any('externalLink' in p or 'vba' in p.lower() for p in z.namelist())
 for p in z.namelist():
  if p.endswith(('.xml','.rels')): ET.fromstring(z.read(p))
 sh=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
 cells={n.get('r'):n for n in sh.findall('.//m:c',ns)}
 for addr,val in {'B6':2000,'B9':2000,'B12':100,'B13':2000*3600/c.t,'B17':(sum(f['charge_grid_wh']+f['process_wh'] for f in r['Facilities'])/1000)*r['Assumptions'][0]['electricity_inr_kwh']}.items():
  assert cells[addr].find('m:f',ns) is not None
  assert abs(float(cells[addr].find('m:v',ns).text)-val)<1e-7
 assert 'xl/charts/chart1.xml' in z.namelist() and 'xl/styles.xml' in z.namelist()
 assert (ET.fromstring(z.read('docProps/core.xml')).findtext('{http://purl.org/dc/elements/1.1/}creator') or '') == ''
(out/'SORTIVA_Operations.xlsx').write_bytes(b)
details={'scenario_source':source.as_posix(),'scenario_rows':len(scenarios),'simulated_seconds':c.t,'terminal':c.terminal,'row_counts':{k:len(v) for k,v in r.items()},'campus_totals':{k:sum(f[k] for f in r['Facilities']) for k in ['robots','received','registered','dispatched','robot_wh','charge_grid_wh','process_wh','recovery_count']}}
(out/'workbook_validation.json').write_text(json.dumps(details,indent=2))
print(json.dumps(details,indent=2))
