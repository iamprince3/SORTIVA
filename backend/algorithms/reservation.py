"""Bounded-horizon space-time planning on a synthetic grid, not physical robot control."""
from collections import deque
from heapq import heappush, heappop


def distance_field(world, goal):
    if not world.free(goal):
        return {}
    dist = {goal: 0}
    q = deque([goal])
    while q:
        p = q.popleft()
        for n in world.neighbors(p):
            if n not in dist:
                dist[n] = dist[p] + 1
                q.append(n)
    return dist


def reserve_path(path, vertices, edges):
    for t, p in enumerate(path):
        vertices.add((t, p))
        if t:
            edges.add((t, path[t-1], p))


def space_time_path(world, start, goal, horizon, vertices, edges, distances=None):
    """Find best progress over a fixed horizon; reserve vertices and reverse edges.

    Returns horizon+1 cells, including waits. None means no feasible full-horizon
    path. This is a bounded planner, not a complete MAPF solver.
    """
    if horizon < 1 or not world.free(start) or not world.free(goal):
        return None
    if (0, start) in vertices:
        return None
    dist = distance_field(world, goal) if distances is None else distances
    if start not in dist:
        return None
    root = (0, start)
    heap = [(dist[start], dist[start], 0, 0, start)]
    best = {root: 0}
    prev = {}
    final = None
    final_score = None
    while heap:
        _, h, waits, t, p = heappop(heap)
        key = (t, p)
        if waits != best.get(key):
            continue
        if t == horizon:
            score = (h, waits, p)
            if final_score is None or score < final_score:
                final, final_score = key, score
            continue
        for n in (*world.neighbors(p), p):
            if n not in dist or (t+1, n) in vertices or (t+1, n, p) in edges:
                continue
            # At goal prefer staying; if blocked, moving away remains permitted.
            penalty = int(n == p and p != goal) + int(p == goal and n != p)
            nw = waits + penalty
            nk = (t+1, n)
            if nw < best.get(nk, float('inf')):
                best[nk] = nw
                prev[nk] = key
                heappush(heap, (t+1+dist[n], dist[n], nw, t+1, n))
    if final is None:
        return None
    route = [final[1]]
    while final != root:
        final = prev[final]
        route.append(final[1])
    return route[::-1]
