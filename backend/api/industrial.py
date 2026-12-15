"""SORTIVA: independent academic warehouse simulation. No hardware access."""
import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from backend.api.dashboard import Dashboard, ResetRequest, SpeedRequest
from backend.models.warehouse import Warehouse
from run_m11 import STRATEGIES

ROOT = Path(__file__).resolve().parents[2]
NAMES = ('ASTER', 'VECTOR', 'RELAY', 'PIVOT', 'ORBIT', 'TERRA')

def mass(job_id):
    return 3 + (job_id * 7) % 18  # illustrative synthetic parcel kg

class HoldMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.held = set()
        self.picked = set()
    def step(self):
        # Hold occupies the cell for every planner. No pickup, dispatch or charging
        # transitions while held. Existing engine accounts standby draw at 10 W.
        prior = {r.id:r.state for r in self.robots if r.id in self.held}
        for r in self.robots:
            if r.id in prior: r.state = 'HOLD'
        try:
            super().step()
        finally:
            for r in self.robots:
                if r.id in prior and r.state == 'HOLD': r.state = prior[r.id]
        self.picked.update(j.id for j in self.jobs if j.state in ('CARRYING','DONE'))
    def snapshot(self):
        s = super().snapshot()
        for r in s['robots']:
            rid = r['id']
            jobs = [j for j in self.jobs if j.robot == rid]
            picked = [j for j in jobs if j.id in self.picked]
            done = [j for j in jobs if j.state == 'DONE']
            cargo = [j for j in jobs if j.state == 'CARRYING']
            r.update(name=NAMES[rid-1], held=rid in self.held, picked_count=len(picked),
                     completed_count=len(done), picked_kg=sum(mass(j.id) for j in picked),
                     delivered_kg=sum(mass(j.id) for j in done), payload_kg=sum(mass(j.id) for j in cargo))
        for j in s['jobs']:
            j.update(parcel_code=f'PKG-{j["id"]:05d}', mass_kg=mass(j['id']), destination='NORTH' if tuple(j['dropoff'])==self.world.dispatch[0] else 'SOUTH')
        s['metrics'].update(delivered_kg=sum(mass(j.id) for j in self.jobs if j.state=='DONE'), held_count=len(self.held))
        return s

CLASSES = {k:type('Industrial'+v.__name__,(HoldMixin,v),{}) for k,v in STRATEGIES.items()}

class IndustrialDashboard(Dashboard):
    def reset(self, req):
        # Preserve original Dashboard reset contract; construct upgraded simulator before saving.
        from uuid import uuid4
        if req.strategy not in CLASSES: raise ValueError('Unknown strategy')
        if hasattr(self,'sim'): self.save()
        self.running=False; self.strategy=req.strategy; self.first_soc=req.first_soc
        self.sim=CLASSES[req.strategy](job_count=req.jobs)
        self.sim.robots[0].soc=req.first_soc
        self.run_id=uuid4().hex; self.error=None; self.save()
    def snapshot(self):
        s=super().snapshot()
        s['project']='SORTIVA'; s['data_class']='SYNTHETIC_SIMULATION'; s['first_soc']=self.first_soc
        return s

class HoldRequest(BaseModel):
    held: bool

def create_industrial_app(db_path=ROOT/'database'/'sortiva_runs.sqlite'):
    @asynccontextmanager
    async def lifespan(app):
        app.state.dash=IndustrialDashboard(db_path)
        async def loop():
            while True:
                d=app.state.dash
                await asyncio.sleep(1/d.speed)
                if d.running: d.step()
        worker=asyncio.create_task(loop())
        try: yield
        finally:
            worker.cancel()
            try: await worker
            except asyncio.CancelledError: pass
            app.state.dash.running=False; app.state.dash.save()
    app=FastAPI(title='SORTIVA — Industrial Simulation',lifespan=lifespan)
    def d(): return app.state.dash
    @app.get('/api/world')
    async def world():
        w=Warehouse()
        return {k:getattr(w,k) for k in ('width','height','racks','loading','dispatch','chargers','starts')} | {'building_height_m':8,'door_width_m':6,'robot_names':NAMES}
    @app.get('/api/state')
    async def state(): return d().snapshot()
    @app.post('/api/reset')
    async def reset(req:ResetRequest):
        try: d().reset(req)
        except ValueError as e: raise HTTPException(422,str(e)) from e
        return d().snapshot()
    @app.post('/api/start')
    async def start():
        if d().status not in ('PAUSED','RUNNING'): raise HTTPException(409,'Reset finished run first')
        d().running=True; return d().snapshot()
    @app.post('/api/pause')
    async def pause():
        d().running=False; d().save(); return d().snapshot()
    @app.post('/api/step')
    async def step():
        if d().running: raise HTTPException(409,'Pause before stepping')
        d().step(); return d().snapshot()
    @app.post('/api/speed')
    async def speed(req:SpeedRequest):
        d().speed=req.speed; return d().snapshot()
    @app.post('/api/robots/{rid}/hold')
    async def hold(rid:int,req:HoldRequest):
        if rid not in [r.id for r in d().sim.robots]: raise HTTPException(404,'Unknown robot')
        if req.held: d().sim.held.add(rid)
        else: d().sim.held.discard(rid)
        # Remove stale predicted paths after command. Planner recalculates next tick.
        if hasattr(d().sim,'planned_paths'): d().sim.planned_paths={}
        return d().snapshot()
    @app.get('/api/history')
    async def history(): return d().history()
    @app.get('/api/benchmark')
    async def benchmark():
        p=ROOT/'validation'/'m11_benchmark.json'
        return {'available':p.exists(),'rows':json.loads(p.read_text(encoding='utf-8')) if p.exists() else []}
    @app.websocket('/ws')
    async def ws(socket:WebSocket):
        await socket.accept()
        try:
            while True:
                await socket.send_json(d().snapshot()); await asyncio.sleep(.15)
        except (WebSocketDisconnect,RuntimeError): pass
    return app
