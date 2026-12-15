"""Additive experimental strategies; M10 files are unchanged."""
from collections import Counter
from backend.simulation.engine import FleetSimulation
from backend.models.warehouse import battery_step
from backend.algorithms.pathfinding import astar
from backend.algorithms.reservation import distance_field, reserve_path, space_time_path

class FIFOComparison(FleetSimulation):
    """First available robot by ID, same conservative traffic gate as M10."""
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
                    choices.append((r.id,r.id,r))
            if not choices: continue
            _,_,r=min(choices,key=lambda x:(x[0],x[1]))
            r.job=job.id; r.state='TO_PICKUP'; job.state='ASSIGNED'; job.robot=r.id
        for r in self.robots:
            if r.state=='IDLE' and r.cell in self.world.loading+self.world.dispatch+self.world.chargers:
                r.state='TO_PARK'


class ReservedFleet(FleetSimulation):
    """M10 allocation with rotating-priority, rolling-horizon reservation planning."""
    def __init__(self, *args, horizon=6, **kwargs):
        super().__init__(*args, **kwargs)
        if not 1 <= horizon <= 20:
            raise ValueError('horizon must be in [1,20]')
        self.horizon = horizon
        self._fields = {}
        self.planned_paths = {}

    def _planned_moves(self):
        h = self.horizon
        occupied = {r.cell for r in self.robots}
        paths = {r.id: [r.cell]*(h+1) for r in self.robots}
        offset = self.time_s % len(self.robots)
        for r in self.robots[offset:] + self.robots[:offset]:
            goal = self._goal(r)
            if goal is None or goal == r.cell or r.soc < 60/3600:
                continue
            vertices, edges = set(), set()
            for rid, path in paths.items():
                if rid != r.id:
                    reserve_path(path, vertices, edges)
            # Preserve M10 conservative rule: no entering a currently occupied
            # cell in the next tick, even when it is scheduled to be vacated.
            vertices.update((1,p) for p in occupied-{r.cell})
            if goal not in self._fields:
                self._fields[goal] = distance_field(self.world, goal)
            route = space_time_path(self.world, r.cell, goal, h, vertices, edges, self._fields[goal])
            if route is not None:
                paths[r.id] = route
        self.planned_paths = paths
        return {rid: route[1] for rid,route in paths.items() if route[1] != route[0]}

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
        proposals = self._planned_moves()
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

