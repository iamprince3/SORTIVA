"""Synthetic warehouse geometry, metres on a unit grid. No hardware interface."""
from dataclasses import dataclass
from math import isfinite
from functools import cached_property

Cell = tuple[int, int]

@dataclass(frozen=True)
class Warehouse:
    width: int = 40
    height: int = 30
    racks: tuple[tuple[int,int,int,int], ...] = tuple((x,y,2,3) for y in (5,11,17,23) for x in (5,10,15,20,25,30))
    loading: tuple[Cell, ...] = ((2,3),(2,26))
    dispatch: tuple[Cell, ...] = ((37,3),(37,26))
    chargers: tuple[Cell, ...] = ((2,0),(5,0),(8,0))
    starts: tuple[Cell, ...] = ((2,2),(3,2),(4,2),(5,2),(6,2),(7,2))

    @cached_property
    def obstacles(self):
        return frozenset((x+dx,y+dy) for x,y,w,h in self.racks for dx in range(w) for dy in range(h))

    def free(self, p: Cell) -> bool:
        return 0 <= p[0] < self.width and 0 <= p[1] < self.height and p not in self.obstacles

    def neighbors(self, p: Cell):
        x,y=p
        return tuple(q for q in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)) if self.free(q))


def battery_step(soc: float, power_w: float, seconds: float, capacity_wh: float=100.0, charging: bool=False, efficiency: float=0.9) -> tuple[float,float]:
    """Return bounded SOC (%) and signed change of stored energy (Wh)."""
    if not all(isfinite(v) for v in (soc,power_w,seconds,capacity_wh,efficiency)) or not (0<=soc<=100 and power_w>=0 and seconds>=0 and capacity_wh>0 and 0<efficiency<=1):
        raise ValueError('Invalid battery model inputs')
    delta=power_w*seconds/3600*(efficiency if charging else -1)
    out=max(0.0,min(100.0,soc+100*delta/capacity_wh))
    return out,(out-soc)*capacity_wh/100
