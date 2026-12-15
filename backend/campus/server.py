"""Local, simulated campus only. No hardware interfaces or external networking."""
import asyncio,csv,io,zipfile
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from fastapi import FastAPI,HTTPException,WebSocket,WebSocketDisconnect
from fastapi.responses import Response
from pydantic import BaseModel,Field
from backend.campus.model import *

class Configuration(BaseModel):
    robots:int=Field(10,ge=1,le=30)
    parcels:int=Field(200,ge=1,le=2000)
    policy:str='NEAREST'
    robot_cost_inr:float=Field(1500000,ge=0,le=1e9)
    electricity_inr_kwh:float=Field(9,ge=0,le=1000)
class Selection(BaseModel): facility:int=Field(ge=1,le=10)
class Speed(BaseModel): speed:int=Field(ge=1,le=3000)
class Hold(BaseModel): robot:str;held:bool
class Door(BaseModel): open:bool

def csv_bytes(rows):
    out=io.StringIO(newline='');rows=list(rows)
    if rows:
        w=csv.DictWriter(out,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    return out.getvalue().encode('utf-8-sig')

def export_rows(campus):
    frows=[];rrows=[];prows=[];recovery=[]
    for f in campus.facilities:
        s=f.stats();a=f.a
        frows.append({k:s[k] for k in ('id','seconds','robots','total','received','registered','dispatched','stored','peak_slots','throughput_h','robot_wh','charge_grid_wh','process_wh','distance_m','wait_s','hold_s','conflicts','blocked','stall_s','recovery_count','active_cycles','depleted')})
        for r in f.robots:
            rrows.append(dict(facility=f.id,robot=r.id,name=r.name,state=r.state,held=r.held,soc=r.soc,picks=r.picks,picked_kg=r.picked_kg,transfers=r.deliveries,transferred_kg=r.delivered_kg,distance_m=r.distance_m,energy_wh=r.energy_wh,charge_grid_wh=r.grid_wh,wait_s=r.waiting_s,hold_s=r.hold_s,charge_s=r.charge_s,yields=r.yields))
        for p in f.parcels.values():
            prows.append(dict(facility=f.id,parcel=p.id,mass_kg=p.mass_kg,destination=p.destination+1,stage=p.stage,arrival_s=p.arrival_s,registered_s=p.registered_s,stored_s=p.stored_s,dispatched_s=p.dispatched_s,inbound_robot=p.inbound_robot,outbound_robot=p.outbound_robot))
        recovery.extend(f.recovery_log)
    return {'Facilities':frows,'Robots':rrows,'Parcels':prows,'Assumptions':[asdict(campus.a)],'Recovery_Events':recovery}

def raw_zip(campus):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for name,rows in export_rows(campus).items():z.writestr(name+'.csv',csv_bytes(rows))
        z.writestr('README.txt','Synthetic simulation snapshot. Robot transfers count both storage and sort legs; dispatched parcels count only final exit. Energy draw at battery and grid charging are separate; do not add both as electricity consumption. The live Operations workbook is also available from the control room. Recovery events retain the most recent 500 per warehouse. Blank timestamps denote events not yet reached. Costs are editable assumptions, not supplier quotes.')
    return out.getvalue()

def create_app():
    campus=Campus();lock=asyncio.Lock()
    @asynccontextmanager
    async def lifespan(app):
        async def loop():
            nonlocal campus
            credit=0.
            while True:
                await asyncio.sleep(.05)
                async with lock:
                    if not campus.running:credit=0.;continue
                    credit=min(30.,credit+campus.speed*.05/STEP_S)
                    ticks=int(credit);credit-=ticks
                    for _ in range(ticks):
                        if not campus.running:break
                        campus.step()
        task=asyncio.create_task(loop())
        try:yield
        finally:
            task.cancel()
            try:await task
            except asyncio.CancelledError:pass
    app=FastAPI(title='SORTIVA',lifespan=lifespan)
    @app.get('/campus/state')
    async def state():
        async with lock:return campus.snapshot()
    @app.get('/campus/geometry')
    async def geometry():return dict(site_acres=ACRES,site_sqft=SITE_FT,building_ft=BUILDING_FT,width=WIDTH,height=HEIGHT,cell_m=CELL_M,racks=RACKS,slots=SLOTS,inbound=INBOUND,sort=SORT,chargers=CHARGERS,parking=PARK)
    @app.post('/campus/configure')
    async def configure(cfg:Configuration):
        nonlocal campus
        if cfg.policy not in ('FIFO','NEAREST'):raise HTTPException(400,'Invalid dispatch policy')
        async with lock:
            old=campus;campus=Campus(cfg.robots,cfg.parcels,cfg.policy,Assumptions(robot_cost_inr=cfg.robot_cost_inr,electricity_inr_kwh=cfg.electricity_inr_kwh));campus.selected=old.selected;campus.speed=old.speed
            return campus.snapshot()
    @app.post('/campus/select')
    async def select(sel:Selection):
        async with lock:campus.selected=sel.facility;return campus.snapshot()
    @app.post('/campus/run')
    async def run():
        async with lock:
            if campus.terminal:raise HTTPException(409,"Reset a completed or capped scenario")
            campus.running=True;return campus.snapshot()
    @app.post('/campus/pause')
    async def pause():
        async with lock:campus.running=False;return campus.snapshot()
    @app.post('/campus/step')
    async def step():
        async with lock:
            if campus.running:raise HTTPException(409,'Pause before stepping')
            campus.step();return campus.snapshot()
    @app.post('/campus/speed')
    async def speed(sp:Speed):
        async with lock:campus.speed=sp.speed;return campus.snapshot()
    @app.post('/campus/hold')
    async def hold(req:Hold):
        async with lock:
            r=next((r for f in campus.facilities for r in f.robots if r.id==req.robot),None)
            if r is None:raise HTTPException(404,'Unknown robot')
            r.held=req.held;return campus.snapshot()
    @app.post('/campus/door')
    async def door(req:Door):
        async with lock:campus.facilities[campus.selected-1].doors_open=req.open;return campus.snapshot()
    @app.get('/campus/export')
    async def export():
        async with lock:data=raw_zip(campus)
        return Response(data,media_type='application/zip',headers={'Content-Disposition':'attachment; filename="SORTIVA_Raw_Data.zip"'})
    @app.get('/campus/workbook')
    async def workbook():
        from backend.campus.workbook import build_workbook
        async with lock:
            rows=export_rows(campus);context=dict(time=campus.t,terminal=campus.terminal,running=campus.running,policy=campus.policy)
        data=await asyncio.to_thread(build_workbook,rows,context)
        return Response(data,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename="SORTIVA_Operations_Current.xlsx"','Cache-Control':'no-store'})
    @app.websocket('/campus/stream')
    async def stream(ws:WebSocket):
        await ws.accept()
        try:
            while True:
                async with lock:s=campus.snapshot()
                await ws.send_json(s);await asyncio.sleep(.2)
        except WebSocketDisconnect:pass
    return app
