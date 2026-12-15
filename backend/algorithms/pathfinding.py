"""Deterministic four-neighbor A* for the virtual warehouse."""
from heapq import heappush, heappop
from backend.models.warehouse import Warehouse, Cell

def manhattan(a: Cell,b: Cell)->int:
    return abs(a[0]-b[0])+abs(a[1]-b[1])

def astar(world: Warehouse, start: Cell, goal: Cell, blocked=())->list[Cell]|None:
    forbidden=set(blocked)-{start}
    if not world.free(start) or not world.free(goal) or goal in forbidden:
        return None
    heap=[(manhattan(start,goal),0,start)]
    dist={start:0}; prev={}
    while heap:
        _,g,p=heappop(heap)
        if g!=dist[p]: continue
        if p==goal:
            path=[p]
            while p!=start:
                p=prev[p]; path.append(p)
            return path[::-1]
        for q in world.neighbors(p):
            if q in forbidden: continue
            cost=g+1
            if cost<dist.get(q,float('inf')):
                dist[q]=cost; prev[q]=p
                heappush(heap,(cost+manhattan(q,goal),cost,q))
    return None
