"""Discrete-time virtual fleet. Python owns state; no OPC UA or physical I/O."""
from dataclasses import dataclass, asdict
from collections import Counter
from backend.models.warehouse import Warehouse, Cell, battery_step
from backend.algorithms.pathfinding import astar, manhattan

@dataclass
class Job:
    id: int
    pickup: Cell
    dropoff: Cell
    state: str='QUEUED'
    robot: int|None=None
    completed_at: int|None=None

@dataclass
class Robot:
    id: int
    cell: Cell
    soc: float=100.0
    state: str='IDLE'
    job: int|None=None
    charger: Cell|None=None
    distance_m: int=0
    waiting_s: int=0
    energy_used_wh: float=0.0
    energy_stored_wh: float=0.0

class FleetSimulation:
    def __init__(self, world=None, job_count=12):
        self.world=world or Warehouse()
        self.robots=[Robot(i+1,p) for i,p in enumerate(self.world.starts)]
        self.jobs=[Job(i+1,self.world.loading[i%2],self.world.dispatch[(i//2)%2]) for i in range(job_count)]
        self.time_s=0; self.vertex_requests=0; self.edge_requests=0; self.blocked_moves=0
        self.stall_ticks=0

    def _job(self,r): return self.jobs[r.job-1] if r.job is not None else None

    def _goal(self,r):
        if r.state=='TO_PICKUP': return self._job(r).pickup
        if r.state=='TO_DROPOFF': return self._job(r).dropoff
        if r.state=='TO_CHARGE': return r.charger
        if r.state=='TO_PARK': return self.world.starts[r.id-1]
        return None

    def _assign(self):
        occupied={r.cell for r in self.robots}
        reserved={r.charger for r in self.robots if r.charger is not None}
        for r in self.robots:
            if r.state=='IDLE' and r.soc<=30:
                options=[c for c in self.world.chargers if c not in reserved and (c not in occupied or c==r.cell)]
                routes=[(len(p),c) for c in options if (p:=astar(self.world,r.cell,c)) is not None]
                if routes:
                    _,r.charger=min(routes); reserved.add(r.charger); r.state='TO_CHARGE'
        for job in self.jobs:
            if job.state!='QUEUED': continue
            choices=[]
            delivery=astar(self.world,job.pickup,job.dropoff)
            if delivery is None: continue
            for r in self.robots:
                if r.state!='IDLE' or r.soc<=30: continue
                path=astar(self.world,r.cell,job.pickup)
                if path is not None:
                    choices.append((len(path),r.id,r))
            if not choices: continue
            _,_,r=min(choices,key=lambda x:(x[0],x[1]))
            r.job=job.id; r.state='TO_PICKUP'; job.state='ASSIGNED'; job.robot=r.id
        for r in self.robots:
            if r.state=='IDLE' and r.cell in self.world.loading+self.world.dispatch+self.world.chargers:
                r.state='TO_PARK'

    def _arrivals(self):
        transitions=0
        for r in self.robots:
            if r.state=='TO_PICKUP' and r.cell==self._goal(r):
                r.state='TO_DROPOFF'; self._job(r).state='CARRYING'; transitions+=1
            elif r.state=='TO_DROPOFF' and r.cell==self._goal(r):
                j=self._job(r); j.state='DONE'; j.completed_at=self.time_s
                r.job=None; r.state='IDLE'; transitions+=1
            elif r.state=='TO_PARK' and r.cell==self._goal(r):
                r.state='IDLE'; transitions+=1
            elif r.state=='TO_CHARGE' and r.cell==r.charger:
                r.state='CHARGING'; transitions+=1
        return transitions

    def step(self):
        self._assign(); transitions=self._arrivals()
        occupied={r.cell for r in self.robots}
        requests={}; proposals={}
        # Unconstrained request counts measure potential conflicts, not actual collisions.
        for r in self.robots:
            goal=self._goal(r)
            if goal is None or r.cell==goal or r.soc<60/3600: continue
            route=astar(self.world,r.cell,goal)
            if route and len(route)>1: requests[r.id]=route[1]
            route=astar(self.world,r.cell,goal,occupied-{r.cell})
            if route and len(route)>1: proposals[r.id]=route[1]
        counts=Counter(requests.values())
        self.vertex_requests+=sum(n*(n-1)//2 for n in counts.values())
        for i,a in enumerate(self.robots):
            for b in self.robots[i+1:]:
                if requests.get(a.id)==b.cell and requests.get(b.id)==a.cell: self.edge_requests+=1
        taken=set(); moved=set()
        offset=self.time_s%len(self.robots)
        for r in self.robots[offset:]+self.robots[:offset]:
            q=proposals.get(r.id)
            if q is not None and q not in taken and q not in occupied:
                r.cell=q; taken.add(q); moved.add(r.id); r.distance_m+=1
            elif self._goal(r) is not None and r.cell!=self._goal(r):
                r.waiting_s+=1; self.blocked_moves+=1
        self.time_s+=1
        for r in self.robots:
            charging=r.state=='CHARGING'
            power=120 if charging else (60 if r.id in moved else (10 if r.state!='IDLE' else 0))
            r.soc,delta=battery_step(r.soc,power,1,charging=charging)
            if delta<0: r.energy_used_wh-=delta
            else: r.energy_stored_wh+=delta
            if charging and r.soc>=100:
                r.state='IDLE'; r.charger=None; transitions+=1
            elif not charging and r.soc<=0 and r.state!='IDLE':
                r.state='FAULTED'
                if r.job is not None:
                    self._job(r).state='FAILED'; r.job=None
                r.charger=None; transitions+=1
        transitions+=self._arrivals()
        if not moved and not transitions and any(r.state in ('TO_PICKUP','TO_DROPOFF','TO_CHARGE','TO_PARK') for r in self.robots): self.stall_ticks+=1
        else: self.stall_ticks=0
        assert len({r.cell for r in self.robots})==len(self.robots)
        assert all(self.world.free(r.cell) for r in self.robots)

    def snapshot(self):
        done=sum(j.state=='DONE' for j in self.jobs)
        return {'time_s':self.time_s,'robots':[asdict(r) for r in self.robots], 'jobs':[asdict(j) for j in self.jobs], 'metrics':{'completed':done,'total':len(self.jobs),'throughput_per_hour':done*3600/self.time_s if self.time_s else 0,'distance_m':sum(r.distance_m for r in self.robots),'waiting_s':sum(r.waiting_s for r in self.robots),'energy_used_wh':sum(r.energy_used_wh for r in self.robots),'vertex_requests':self.vertex_requests,'edge_requests':self.edge_requests,'blocked_moves':self.blocked_moves,'stall_ticks':self.stall_ticks}}
