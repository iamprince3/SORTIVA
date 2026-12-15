"""SORTIVA: synthetic multi-site logistics research simulation. No physical I/O."""
from dataclasses import dataclass, asdict, field
from functools import lru_cache
from collections import deque, Counter
from math import isfinite
from heapq import heappop, heappush

ACRES=2500; SITE_FT=43560*ACRES; BUILDING_FT=(1000,500,40)
CELL_M=5.08; WIDTH=60; HEIGHT=30; STEP_S=5
NAMES=('ASTER','VECTOR','RELAY','PIVOT','ORBIT','TERRA','NOVA','ATLAS','DELTA','LYNX')
STAGES=('ON_TRUCK','RECEIVING','SCANNED','CONVEYOR','READY','TO_STORAGE','STORED','TO_SORT','SORTING','DISPATCH_QUEUE','DISPATCHED')
@dataclass(frozen=True)
class Assumptions:
    robot_cost_inr: float=1500000
    electricity_inr_kwh: float=9.0
    capacity_wh: float=3000
    charger_w: float=800
    efficiency: float=.9
    idle_w: float=35
    move_w: float=150
    payload_w_per_kg: float=3
    scanner_w: float=100
    conveyor_w: float=1200
    dock_w: float=600
    sorting_w: float=300

    def __post_init__(self):
        if not all(isfinite(x) and x>=0 for x in asdict(self).values()):
            raise ValueError('Assumptions must be finite and nonnegative')
        if self.capacity_wh<=0 or not 0<self.efficiency<=1:
            raise ValueError('Battery capacity and charge efficiency out of range')

@dataclass
class Parcel:
    id: str; mass_kg: int; destination: int; arrival_s: int
    stage: str='ON_TRUCK'; ready_s: int=0; slot: tuple|None=None
    inbound_robot: str|None=None; outbound_robot: str|None=None
    registered_s: int|None=None; stored_s: int|None=None; dispatched_s: int|None=None

@dataclass
class Robot:
    id: str; name: str; cell: tuple; home: tuple
    soc: float=100.; state: str='IDLE'; held: bool=False
    parcel: str|None=None; goal: tuple|None=None; next_cell: tuple|None=None
    distance_m: float=0.; energy_wh: float=0.; grid_wh: float=0.; hold_s: int=0; waiting_s: int=0
    picks: int=0; picked_kg: int=0; deliveries: int=0; delivered_kg: int=0
    charge_s: int=0; wait_steps: int=0; cargo: bool=False; yields: int=0; charge_requested: bool=False

# Aisles deliberately wide at this coarse resolution; not surveyed geometry.
RACKS=tuple((x,y,4,1) for y in (5,9,13,17,21,25) for x in (12,19,26,33,40,47))
OBSTACLES=frozenset((x+dx,y+dy) for x,y,w,h in RACKS for dx in range(w) for dy in range(h))
SLOTS=tuple((x+dx,y-1) for x,y,w,h in RACKS for dx in range(w))
INBOUND=((5,3),(5,8),(5,13),(5,18),(5,23),(5,27))
SORT=((54,3),(54,8),(54,13),(54,18),(54,23),(54,27))
CHARGERS=tuple((x,1) for x in range(10,51,5))
PARK=tuple((x,y) for y in (28,29) for x in range(9,50,2))
def free(p): return 0<=p[0]<WIDTH and 0<=p[1]<HEIGHT and p not in OBSTACLES
@lru_cache(maxsize=None)
def neighbors(p):
    x,y=p; return tuple(q for q in ((x+1,y),(x,y+1),(x-1,y),(x,y-1)) if free(q))
@lru_cache(maxsize=512)
def field_to(goal):
    d={goal:0}; q=deque([goal])
    while q:
        p=q.popleft()
        for n in neighbors(p):
            if n not in d: d[n]=d[p]+1; q.append(n)
    return d

def route(start,goal,limit=20):
    if goal is None or not free(start) or not free(goal):return [start]
    d=field_to(goal); out=[start]
    if start not in d:return out
    for _ in range(limit):
        if out[-1]==goal:break
        n=min((p for p in neighbors(out[-1]) if d.get(p,99999)<d[out[-1]]),key=lambda p:(d[p],p),default=None)
        if n is None:break
        out.append(n)
    return out

def detour(start,goal,forbidden):
    # A* over current occupancy; a temporarily occupied goal waits or uses a neighbor.
    if not free(start) or not free(goal) or goal in forbidden:return None
    d=field_to(goal)
    if start not in d:return None
    heap=[(d[start],0,start)]; cost={start:0}; parent={}
    while heap:
        _,g,p=heappop(heap)
        if g!=cost[p]:continue
        if p==goal:
            path=[p]
            while p!=start:
                p=parent[p];path.append(p)
            return path[::-1]
        for q in neighbors(p):
            if q in forbidden:continue
            if g+1<cost.get(q,99999):
                cost[q]=g+1;parent[q]=p;heappush(heap,(g+1+d[q],g+1,q))
    return None

class Facility:
    def __init__(self,index,robots=10,parcels=200,policy='NEAREST',a=None):
        if not 1<=index<=10 or not 1<=robots<=30 or not 1<=parcels<=2000 or policy not in ('FIFO','NEAREST'):raise ValueError('Invalid scenario')
        self.index=index; self.id=f'WH-{index:02}'; self.a=a or Assumptions(); self.policy=policy; self.t=0
        self.robots=[Robot(f'{self.id}-AMR-{i+1:02}',NAMES[i%10]+(f'-{i//10+1}' if i>=10 else ''),PARK[i],PARK[i]) for i in range(robots)]
        self.parcels={f'{self.id}-P-{i+1:05}':Parcel(f'{self.id}-P-{i+1:05}',3+(7*(i+1))%18,i%6,(i//40)*300) for i in range(parcels)}
        self.slots={}; self.last_progress=0; self.stall_s=0; self.conflicts=0; self.blocked=0; self.grid_process_wh=0.; self.peak_storage=0; self.events=[]
        self.inbound=deque(self.parcels.values()); self.queues={s:deque() for s in STAGES[1:]}; self.ready=deque(); self.sort_ready=deque()
        self.dispatched_count=0
        self.doors_open=False; self.paths={}; self.recovery_count=0; self.cycles_detected=0; self.active_cycles=0; self.recovery_log=deque(maxlen=500)
    def change(self,p,stage,delay=0):
        p.stage=stage; p.ready_s=self.t+delay
        if stage in ('RECEIVING','SCANNED','CONVEYOR','STORED','SORTING','DISPATCH_QUEUE'):self.queues[stage].append(p)
        elif stage=='READY':self.ready.append(p)
        self.last_progress=self.t
    def advance_pipeline(self):
        # Parallel finite-capacity abstract service queues. No real equipment signals.
        a=self.a; busy=0
        for _ in range(4):
            if not self.inbound or self.inbound[0].arrival_s>self.t:break
            p=self.inbound.popleft();self.change(p,'RECEIVING',10); busy+=1
        if busy:self.grid_process_wh+=a.dock_w*STEP_S/3600
        for old,new,cap,delay,power in [('RECEIVING','SCANNED',2,5,a.scanner_w),('SCANNED','CONVEYOR',4,15,a.conveyor_w),('CONVEYOR','READY',4,0,0),('SORTING','DISPATCH_QUEUE',3,10,a.sorting_w),('DISPATCH_QUEUE','DISPATCHED',3,0,a.dock_w)]:
            q=self.queues[old]; done=0
            while q and q[0].ready_s<=self.t and done<cap:
                p=q.popleft(); self.change(p,new,delay);done+=1
                if new=='SCANNED':p.registered_s=self.t
                if new=='DISPATCHED':p.dispatched_s=self.t;self.dispatched_count+=1
            if done:self.grid_process_wh+=power*STEP_S/3600
        q=self.queues['STORED']
        while q and q[0].ready_s<=self.t:self.sort_ready.append(q.popleft())
    def required_wh(self,r,pickup,drop,mass):
        a=self.a
        first=field_to(pickup)[r.cell]; second=field_to(drop)[pickup]
        charge=min(field_to(c)[drop] for c in CHARGERS)
        # Nominal path energy, detour allowance, and 10% battery reserve.
        return 1.5*(a.move_w*(first+charge)+(a.move_w+a.payload_w_per_kg*mass)*second)*STEP_S/3600 + .10*a.capacity_wh
    def assign(self):
        occupied={r.cell for r in self.robots}; reserved={r.goal for r in self.robots if r.state=='TO_CHARGE'} | {r.cell for r in self.robots if r.state=='CHARGING'}
        idle=[r for r in self.robots if r.state=='IDLE' and not r.held and r.soc>25 and not r.charge_requested]
        # Select a task without removing it from its queue until a feasible robot exists.
        while idle and (self.sort_ready or self.ready):
            retrieval=bool(self.sort_ready)
            q=self.sort_ready if retrieval else self.ready;p=q[0]
            if retrieval:
                target=p.slot;drop=SORT[p.destination];stage='TO_SORT';state='PICK_STORAGE'
            else:
                if len(self.slots)>=len(SLOTS):break
                target=INBOUND[p.destination];stage='TO_STORAGE';state='PICK_INBOUND'
                free_slots=[s for s in SLOTS if s not in self.slots]
                drop=min(free_slots,key=lambda s:(field_to(s)[target]+field_to(SORT[p.destination])[s],s))
            eligible=[r for r in idle if r.soc*self.a.capacity_wh/100>=self.required_wh(r,target,drop,p.mass_kg)]
            if not eligible:
                for r in idle:r.charge_requested=True
                break
            r=eligible[0] if self.policy=='FIFO' else min(eligible,key=lambda r:(field_to(target)[r.cell],-r.soc,r.id))
            q.popleft();idle.remove(r)
            if not retrieval:p.slot=drop;self.slots[drop]=p.id
            r.goal=target;r.parcel=p.id;r.state=state;self.change(p,stage)
            if retrieval:p.outbound_robot=r.id
            else:p.inbound_robot=r.id
        for r in self.robots:
            if r.state=='IDLE' and not r.held and (r.soc<=25 or r.charge_requested):
                avail=[c for c in CHARGERS if c not in reserved and (c not in occupied or c==r.cell)]
                if avail:r.goal=min(avail,key=lambda c:field_to(c)[r.cell]);r.state='TO_CHARGE';reserved.add(r.goal)
            if r.state=='IDLE' and not r.held and r.cell!=r.home:r.state='PARK';r.goal=r.home
        self.peak_storage=max(self.peak_storage,len(self.slots))
    def movement_cost(self,r):
        p=self.parcels.get(r.parcel)
        return (self.a.move_w+self.a.payload_w_per_kg*(p.mass_kg if p and r.cargo else 0))*STEP_S/3600
    def recover_cycles(self,occupied,taken,moved):
        # Goal-occupancy wait-for graph. Only detected cycles are considered;
        # this is a local yield heuristic, not a complete MAPF solver.
        by_cell={r.cell:r for r in self.robots}; by_id={r.id:r for r in self.robots}
        edges={r.id:by_cell[r.goal].id for r in self.robots if r.goal in by_cell and r.goal!=r.cell and not r.held and r.wait_steps>=3}
        cycles=set()
        for origin in edges:
            trail=[]; cur=origin
            while cur in edges and cur not in trail:
                trail.append(cur);cur=edges[cur]
            if cur in trail:cycles.add(tuple(sorted(trail[trail.index(cur):])))
        self.active_cycles=len(cycles);self.cycles_detected+=len(cycles)
        for cycle in sorted(cycles):
            goals={by_id[rid].goal for rid in cycle}
            for rid in sorted(cycle,key=lambda rid:(-by_id[rid].wait_steps,rid)):
                r=by_id[rid]
                if r.held or r.soc*self.a.capacity_wh/100<self.movement_cost(r):continue
                choices=[q for q in neighbors(r.cell) if q not in occupied and q not in taken and q not in goals]
                if not choices:continue
                # Prefer a side cell with onward access to the aisle.
                target=min(choices,key=lambda q:(-sum(n not in occupied for n in neighbors(q)),field_to(r.goal)[q],q))
                old=r.cell;r.cell=target;r.distance_m+=CELL_M;r.yields+=1;r.wait_steps=0;r.next_cell=None
                taken.add(target);moved.add(r.id);self.paths.pop(r.id,None);self.recovery_count+=1;self.last_progress=self.t
                self.recovery_log.append(dict(seconds=self.t,robot=r.id,from_cell=str(old),to_cell=str(target),cycle_size=len(cycle)))
                break
    def arrive(self,r):
        if r.held or r.goal!=r.cell:return
        p=self.parcels.get(r.parcel)
        if r.state in ('PICK_INBOUND','PICK_STORAGE'):
            r.picks+=1;r.picked_kg+=p.mass_kg;r.cargo=True
            if r.state=='PICK_INBOUND':r.state='CARRY_STORAGE';r.goal=p.slot
            else:
                self.slots.pop(p.slot,None);r.state='CARRY_SORT';r.goal=SORT[p.destination]
            self.last_progress=self.t
        elif r.state in ('CARRY_STORAGE','CARRY_SORT'):
            r.deliveries+=1;r.delivered_kg+=p.mass_kg;r.cargo=False
            if r.state=='CARRY_STORAGE':p.stored_s=self.t;self.change(p,'STORED',30)
            else:self.change(p,'SORTING',10)
            r.state='IDLE';r.goal=None;r.parcel=None
        elif r.state=='TO_CHARGE':r.state='CHARGING';r.goal=None;r.charge_s=0
        elif r.state=='PARK':r.state='IDLE';r.goal=None
    def step(self):
        self.t+=STEP_S;self.advance_pipeline()
        for r in self.robots:self.arrive(r)
        self.assign(); occupied={r.cell for r in self.robots}; taken=set(); desires=Counter();moved=set()
        for r in self.robots:
            r.next_cell=None
            if r.goal is not None and r.goal!=r.cell and not r.held:
                d=field_to(r.goal);r.next_cell=min(neighbors(r.cell),key=lambda q:(d.get(q,99999),q));desires[r.next_cell]+=1
        self.conflicts+=sum(v*(v-1)//2 for v in desires.values())
        self.recover_cycles(occupied,taken,moved)
        off=(self.t//STEP_S)%len(self.robots)
        for r in self.robots[off:]+self.robots[:off]:
            if r.next_cell is None or r.id in moved:continue
            p=self.parcels.get(r.parcel)
            if r.soc*self.a.capacity_wh/100 < (self.a.move_w+self.a.payload_w_per_kg*(p.mass_kg if p and r.cargo else 0))*STEP_S/3600:continue
            d=field_to(r.goal); choices=[q for q in neighbors(r.cell) if q not in occupied and q not in taken]
            # after a wait, allow a detour; deterministic priority and no entry into occupied cells
            path=self.paths.get(r.id,[])
            if not path or path[0]!=r.cell or path[-1]!=r.goal or len(path)<2 or path[1] not in choices:
                path=detour(r.cell,r.goal,(occupied-{r.cell})|taken) or []
            best=path[1] if len(path)>1 else None
            if best is not None:
                self.paths[r.id]=path[1:]
                r.cell=best;taken.add(best);moved.add(r.id);r.distance_m+=CELL_M;r.wait_steps=0;self.last_progress=self.t
            else:r.waiting_s+=STEP_S;r.wait_steps+=1;self.blocked+=1
        a=self.a
        for r in self.robots:
            if r.held:r.hold_s+=STEP_S
            if r.state=='CHARGING' and not r.held:
                stored=min((100-r.soc)*a.capacity_wh/100,a.charger_w*a.efficiency*STEP_S/3600);r.soc+=stored/a.capacity_wh*100;r.grid_wh+=stored/a.efficiency;r.charge_s+=STEP_S
                if r.soc>=100-1e-10:r.soc=100;r.state='IDLE';r.goal=None;r.charge_requested=False
            else:
                p=self.parcels.get(r.parcel);power=a.move_w+a.payload_w_per_kg*(p.mass_kg if p and r.cargo else 0) if r.id in moved else a.idle_w
                used=min(r.soc*a.capacity_wh/100,power*STEP_S/3600);r.soc=max(0,r.soc-used/a.capacity_wh*100);r.energy_wh+=used
                if r.soc<=0:r.state='DEPLETED';r.goal=None
            self.arrive(r)
        self.stall_s=self.t-self.last_progress
        assert len({r.cell for r in self.robots})==len(self.robots) and all(free(r.cell) for r in self.robots)
        assert len(self.slots)<=len(SLOTS)
    def stats(self):
        stages=Counter(p.stage for p in self.parcels.values());received=len(self.parcels)-stages['ON_TRUCK'];done=stages['DISPATCHED'];registered=sum(p.registered_s is not None for p in self.parcels.values())
        return dict(id=self.id,seconds=self.t,robots=len(self.robots),total=len(self.parcels),received=received,registered=registered,dispatched=done,stored=stages['STORED'],reserved_slots=len(self.slots),peak_slots=self.peak_storage,stages=dict(stages),throughput_h=done*3600/self.t if self.t else 0,robot_wh=sum(r.energy_wh for r in self.robots),charge_grid_wh=sum(r.grid_wh for r in self.robots),process_wh=self.grid_process_wh,distance_m=sum(r.distance_m for r in self.robots),wait_s=sum(r.waiting_s for r in self.robots),hold_s=sum(r.hold_s for r in self.robots),conflicts=self.conflicts,blocked=self.blocked,stall_s=self.stall_s,recovery_count=self.recovery_count,active_cycles=self.active_cycles,depleted=sum(r.state=='DEPLETED' for r in self.robots))
    def snapshot(self):
        rs=[]
        for r in self.robots:
            p=self.parcels.get(r.parcel); v=asdict(r);v.update(payload_kg=p.mass_kg if p and r.cargo else 0,path=(self.paths.get(r.id,[])[:24] if r.goal is not None and self.paths.get(r.id,[]) and self.paths[r.id][0]==r.cell and self.paths[r.id][-1]==r.goal else route(r.cell,r.goal,24)),blocked_next=r.next_cell if r.wait_steps else None);rs.append(v)
        queue_stages={'receiving':'RECEIVING','scanner':'SCANNED','conveyor':'CONVEYOR','sorting':'SORTING','dispatch':'DISPATCH_QUEUE'}
        lane_counts={name:[0]*len(SORT) for name in queue_stages}
        samples={'sorting':[],'dispatch':[]}
        for name,stage in queue_stages.items():
            for p in self.queues[stage]:
                lane_counts[name][p.destination]+=1
                if name in samples and lane_counts[name][p.destination]<=10:
                    samples[name].append(dict(id=p.id,lane=p.destination,progress=max(0,min(1,1-(p.ready_s-self.t)/10))))
        return dict(**self.stats(),sorting_items=samples['sorting'],dispatch_items=samples['dispatch'],queue_lane_counts=lane_counts,fleet=rs,door_open=self.doors_open,storage=[{'cell':slot,'parcel':pid,'mass_kg':self.parcels[pid].mass_kg} for slot,pid in self.slots.items() if self.parcels[pid].stage in ('STORED','TO_SORT') and not any(r.parcel==pid and r.cargo for r in self.robots)],conveyor_items=[dict(id=p.id,lane=p.destination,progress=max(0,min(1,1-(p.ready_s-self.t)/15))) for p in self.queues['CONVEYOR']],sensors={'receiving':len(self.queues['RECEIVING']),'scanner':len(self.queues['SCANNED']),'conveyor':len(self.queues['CONVEYOR']),'sorting':len(self.queues['SORTING']),'dispatch':len(self.queues['DISPATCH_QUEUE'])})

class Campus:
    def __init__(self,robots=10,parcels=200,policy='NEAREST',a=None):
        self.terminal=None;self.a=a or Assumptions();self.facilities=[Facility(i,robots,parcels,policy,self.a) for i in range(1,11)];self.t=0;self.running=False;self.speed=60;self.selected=1;self.policy=policy
    def step(self):
        if self.terminal:return
        self.t+=STEP_S
        for f in self.facilities:
            if f.dispatched_count<len(f.parcels):f.step()
        if all(f.dispatched_count==len(f.parcels) for f in self.facilities):self.terminal='COMPLETE'
        elif self.t>=86400:self.terminal='HORIZON REACHED'
        if self.terminal:self.running=False
    def snapshot(self):
        return dict(time=self.t,running=self.running,terminal=self.terminal,speed=self.speed,policy=self.policy,selected=self.selected,facilities=[f.stats() for f in self.facilities],facility=self.facilities[self.selected-1].snapshot(),assumptions=asdict(self.a))
