"""Paired energy audit of the two search pipelines. Run from search-v03."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from statistics import mean
import csv
import gzip
import io
import sys

import map_replay as search
from map_replay import core

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'mechanics'))
import arm

TRIALS = 30
SEED = 7042019
ROUTES = ('supplied', 'adaptive_gate')
MAPS = ('aligned','mirror_x')


@dataclass(frozen=True)
class Profile:
    name: str
    mass_g: float | None
    travel_w: float
    look_w: float

    def __post_init__(self):
        if self.travel_w <= 0 or self.look_w <= 0:
            raise ValueError('Power must be positive')

    def travel(self, start, end):
        return core.dist(start,end)/core.SPEED_MPS*self.travel_w/3600

    @property
    def look(self):
        return core.OBSERVE_SECONDS*self.look_w/3600


LEGACY = Profile('legacy',None,core.FLIGHT_POWER_W,core.FLIGHT_POWER_W+core.SENSOR_POWER_W)


def physical(name, density=None, multiplier=1.0):
    grams = 3924 + (arm.mass_delta_g(density) if density is not None else 0)
    # Sensing is included in the 20 W auxiliary load. No second camera charge.
    _,power,_ = arm.estimate(grams,aux_w=20)
    return Profile(name,grams,(power-20)*multiplier+20,power)


PROFILES = (LEGACY, physical('mass3924'),
            *(physical('sleeve'+str(d),d) for d in (1200,1600,2700)),
            physical('travel_low',1600,.9),physical('travel_high',1600,1.1))


@lru_cache(maxsize=16)
def tables(profile):
    points=search.POSITION
    return ({x:tuple(profile.travel(x,y)+profile.look for y in points)
             for x in (*points,search.HOME)},
            tuple(profile.travel(x,search.HOME) for x in points))


def ledger(log,profile):
    """Rebuild the charge on the mission allocation independently from the planner."""
    points=[search.HOME]+[search.POSITION[i] for i,z in log]
    metres=sum(core.dist(a,b) for a,b in zip(points,points[1:]))
    outbound=metres/core.SPEED_MPS*profile.travel_w/3600
    observation=len(log)*profile.look
    home=profile.travel(points[-1],search.HOME)
    left=search.BUDGET-outbound-observation-home
    return dict(movement_wh=outbound,observation_wh=observation,return_wh=home,
                remaining_wh=left,margin_wh=left-core.RESERVE_WH)


def fly(world,supplied,route,profile,*,return_costs=None):
    """Override the planning allowance only. The ledger still prices nominal travel."""
    costs,returns=tables(profile)
    if return_costs is not None:
        returns=return_costs
    planner=search.Planner(supplied,route,costs=costs,returns=returns)
    log=[]
    while (cell:=planner.choose()) is not None:
        z=tuple(core.observe(world,cell,planner.visits[cell],c) for c in (0,1))
        planner.record(cell,z)
        log.append((cell,z))
    bill=ledger(log,profile)
    if bill['margin_wh'] < -1e-9:
        raise ArithmeticError('Insufficient reserve')
    if abs(planner.energy-bill['movement_wh']-bill['observation_wh'])>1e-9:
        raise ArithmeticError('Energy ledger disagreement')
    return log,bill


HIGH = next(p for p in PROFILES if p.name=='travel_high')


def study(trials=TRIALS):
    for group,level in enumerate(core.DIFFICULTIES):
        for j in range(trials):
            seed=SEED+100003*group+17*j
            world=core.make_scenario(seed,level)
            truth={i for i,x in enumerate(world.targets) if x}
            for orientation in MAPS:
                supplied=tuple(search.BASE[i] for i in search.SHIFTS[orientation])
                for route in ROUTES:
                    prior=supplied if route=='supplied' else [search.FLAT]*len(search.CELLS)
                    legacy,_,_=search.fly(world,supplied,route)
                    for profile in PROFILES:
                        frozen=ledger(legacy,profile)
                        log,bill=fly(world,supplied,route,profile)
                        hits=search.confirm(log,prior)
                        yield dict(seed=seed,level=level,orientation=orientation,route=route,
                                   profile=profile.name,steps=len(log),targets=len(truth),
                                   correct=len(hits & truth),false=len(hits-truth),
                                   frozen_margin_wh=frozen['margin_wh'],
                                   high_replay_margin_wh=ledger(log,HIGH)['margin_wh'],**bill)


def summarize(rows):
    for orientation in MAPS:
        for route in ROUTES:
            subset=[r for r in rows if r['orientation']==orientation and r['route']==route]
            baseline={r['seed']:r for r in subset if r['profile']=='legacy'}
            for p in PROFILES:
                group=[r for r in subset if r['profile']==p.name]
                active=[r for r in group if r['targets']]
                delta=[100*(r['correct']-baseline[r['seed']]['correct'])/r['targets'] for r in active]
                yield dict(orientation=orientation,route=route,profile=p.name,
                           mass_g=p.mass_g,travel_w=p.travel_w,look_w=p.look_w,
                           worlds=len(group),nonempty=len(active),
                           frozen_below_reserve=sum(r['frozen_margin_wh'] < -1e-9 for r in group),
                           replanned_below_reserve=sum(r['margin_wh'] < -1e-9 for r in group),
                           high_replay_below_reserve=sum(r['high_replay_margin_wh'] < -1e-9 for r in group),
                           min_high_replay_margin=min(r['high_replay_margin_wh'] for r in group),
                           mean_steps=mean(r['steps'] for r in group),
                           mean_return_wh=mean(r['return_wh'] for r in group),
                           mean_remaining_wh=mean(r['remaining_wh'] for r in group),
                           min_remaining_wh=min(r['remaining_wh'] for r in group),
                           recall_pct=100*mean(r['correct']/r['targets'] for r in active),
                           paired_change_pp=mean(delta),better=sum(x>0 for x in delta),
                           tied=delta.count(0),worse=sum(x<0 for x in delta),
                           false_total=sum(r['false'] for r in group))


def csv_bytes(rows):
    f=io.StringIO()
    writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
    writer.writeheader()
    for row in rows:
        writer.writerow({k:round(v,7) if isinstance(v,float) else v for k,v in row.items()})
    return f.getvalue().encode()


if __name__=='__main__':
    records=list(study())
    out=ROOT/'output'
    out.mkdir(exist_ok=True)
    (out/'mission.csv.gz').write_bytes(gzip.compress(csv_bytes(records),mtime=0))
    (out/'mission_summary.csv').write_bytes(csv_bytes(list(summarize(records))))
