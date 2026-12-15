"""Local virtual warehouse dashboard, no physical I/O or OPC UA session."""
import asyncio
import json
import sqlite3
from contextlib import asynccontextmanager, closing
from pathlib import Path
from uuid import uuid4
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from run_m11 import STRATEGIES
from backend.models.warehouse import Warehouse

ROOT = Path(__file__).resolve().parents[2]

class ResetRequest(BaseModel):
    strategy: str = 'S03_RESERVATION'
    jobs: int = Field(default=12, ge=1, le=36)
    first_soc: float = Field(default=100, ge=0, le=100)

class SpeedRequest(BaseModel):
    speed: int = Field(default=5, ge=1, le=20)

class Dashboard:
    def __init__(self, db_path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, strategy TEXT, jobs INTEGER, first_soc REAL, time_s INTEGER, status TEXT, metrics TEXT)')
        self.speed = 5
        self.reset(ResetRequest())

    def reset(self, req):
        if req.strategy not in STRATEGIES:
            raise ValueError('Unknown strategy')
        if hasattr(self, 'sim'):
            self.save()
        self.running = False
        self.strategy = req.strategy
        self.first_soc = req.first_soc
        self.sim = STRATEGIES[req.strategy](job_count=req.jobs)
        self.sim.robots[0].soc = req.first_soc
        self.run_id = uuid4().hex
        self.error = None
        self.save()

    @property
    def status(self):
        if self.error: return 'ERROR'
        if all(j.state in ('DONE','FAILED') for j in self.sim.jobs):
            return 'COMPLETE' if all(j.state=='DONE' for j in self.sim.jobs) else 'FAILED_TASKS'
        if self.sim.time_s >= 1200: return 'TIME_LIMIT'
        return 'RUNNING' if self.running else 'PAUSED'

    def snapshot(self):
        s = self.sim.snapshot()
        s.update(strategy=self.strategy, speed=self.speed, running=self.running, status=self.status,
                 run_id=self.run_id, error=self.error, planned_paths=getattr(self.sim,'planned_paths',{}),
                 plc_mode='INDEPENDENT_SIMULATION', opcua_connected=False)
        return s

    def save(self):
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.execute('INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?,?)',
                (self.run_id,self.strategy,len(self.sim.jobs),self.first_soc,self.sim.time_s,self.status,json.dumps(self.sim.snapshot()['metrics'])))

    def step(self):
        if self.status in ('COMPLETE','FAILED_TASKS','TIME_LIMIT','ERROR'):
            self.running=False
            return
        try:
            self.sim.step()
        except Exception as exc:
            self.error = f'{type(exc).__name__}: {exc}'
        if self.status in ('COMPLETE','FAILED_TASKS','TIME_LIMIT','ERROR'):
            self.running=False
        if self.sim.time_s % 10 == 0 or not self.running:
            self.save()

    def history(self):
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.row_factory=sqlite3.Row
            rows=db.execute('SELECT * FROM runs ORDER BY rowid DESC LIMIT 30').fetchall()
        return [dict(row)|{'metrics':json.loads(row['metrics'])} for row in rows]


def create_app(db_path=ROOT/'database'/'warehouse_runs.sqlite'):
    @asynccontextmanager
    async def lifespan(app):
        app.state.dash=Dashboard(db_path)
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
            app.state.dash.running=False
            app.state.dash.save()
    app=FastAPI(title='Warehouse Robotics — Virtual Fleet',lifespan=lifespan)
    def d(): return app.state.dash
    @app.get('/api/world')
    def world():
        w=Warehouse()
        return {k:getattr(w,k) for k in ('width','height','racks','loading','dispatch','chargers','starts')}
    @app.get('/api/state')
    async def state(): return d().snapshot()
    @app.post('/api/reset')
    async def reset(req: ResetRequest):
        try: d().reset(req)
        except ValueError as e: raise HTTPException(422,str(e)) from e
        return d().snapshot()
    @app.post('/api/start')
    async def start():
        if d().status not in ('PAUSED','RUNNING'): raise HTTPException(409,'Reset finished run first')
        d().running=True
        return d().snapshot()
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
    @app.get('/api/history')
    async def history(): return d().history()
    @app.get('/api/benchmark')
    def benchmark():
        path=ROOT/'validation'/'m11_benchmark.json'
        return {'available':path.exists(),'rows':json.loads(path.read_text(encoding='utf-8')) if path.exists() else []}
    @app.websocket('/ws')
    async def ws(socket:WebSocket):
        # Browser connection is read-only; state changes use explicit local HTTP controls.
        await socket.accept()
        try:
            while True:
                await socket.send_json(d().snapshot())
                await asyncio.sleep(.15)
        except (WebSocketDisconnect,RuntimeError): pass
    return app

app=create_app()
