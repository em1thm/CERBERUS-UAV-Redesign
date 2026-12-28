"""Compare routes, then re-score the same observations with two confirmation priors.

Python 3.10+ and the standard library. Run python map_replay.py in search-v03.
Only the simulator and the final evaluator see the synthetic world.
"""
import csv
import random
from functools import lru_cache
from pathlib import Path
from statistics import mean
import cerberus_v03 as core
from map_study import MAPS

N = core.GRID
CELLS = tuple(range(N*N))
BUDGET = 20.0
BASE_SEED = 391071
TRIALS = 50
ROUTES = ('supplied', 'flat', 'mixture', 'adaptive')
FOLLOW_UP = ('supplied', 'mixture', 'adaptive', 'supplied_gate', 'mixture_gate', 'adaptive_gate')
SECOND_SEED = 910177
SHIFTS = {**MAPS, 'shift_3': tuple(r*N + (c-3)%N for r in range(N) for c in range(N))}
POSITION = tuple(map(core.xy, CELLS))
HOME = (0.0, 0.0)
RETURN = tuple(core.move_energy(core.dist(x, HOME)) for x in POSITION)
COST = {x: tuple(core.move_energy(core.dist(x, y))+core.observation_energy()
                 for y in POSITION) for x in (*POSITION, HOME)}
BASE = tuple(tuple(core.state_prior(i)) for i in CELLS)
FLAT = tuple(mean(column) for column in zip(*BASE))


@lru_cache(maxsize=4096)
def update(prior, observation):
    states, evidence = core.posterior(prior, observation)
    return tuple(states), evidence


def hypotheses(supplied):
    """Construct possible orientations from the supplied map alone."""
    return [[supplied[i] for i in mapping] for mapping in MAPS.values()]


class Planner:
    """The online score ranks cells and stops revisits. Final labels are separate."""
    def __init__(self, supplied, route, *, costs=COST, returns=RETURN):
        self.costs = costs
        self.returns = returns
        self.use_gate = route.endswith('_gate')
        route = route.removesuffix('_gate')
        self.verifier = [FLAT]*len(CELLS)
        if route not in ROUTES:
            raise ValueError(route)
        self.route = route
        if route == 'flat':
            self.maps = [[FLAT]*len(CELLS)]
        elif route == 'supplied':
            self.maps = [list(supplied)]
        else:
            self.maps = hypotheses(supplied)
        self.weights = [1.0] if len(self.maps)==1 else [0.50, 0.25, 0.25]
        self.risks = [[core.state_target_probability(x) for x in grid] for grid in self.maps]
        self.visits = [0]*len(CELLS)
        self.location = HOME
        self.energy = 0.0

    def choose(self):
        best = None
        costs = self.costs[self.location]
        for i in CELLS:
            if self.visits[i] >= core.MAX_VISITS_PER_CELL:
                continue
            cost = costs[i]
            if self.energy + cost + self.returns[i] + core.RESERVE_WH > BUDGET + 1e-12:
                continue
            p = self.risks[0][i]
            if len(self.maps)>1:
                a,b,c = self.weights
                p = a*p + b*self.risks[1][i] + c*self.risks[2][i]
            # Keep the ranking rule fixed. Only the stop decision changes.
            stop_p = core.state_target_probability(self.verifier[i]) if self.use_gate else p
            if stop_p >= core.CONFIRM_THRESHOLD:
                continue
            key = (p, -cost, -i)
            if best is None or key > best:
                best = key
        return None if best is None else -best[2]

    def record(self, i, observation):
        self.energy += self.costs[self.location][i]
        self.location = POSITION[i]
        self.visits[i] += 1
        self.verifier[i], _ = update(self.verifier[i], observation)
        evidence = []
        for grid, risks, weight in zip(self.maps, self.risks, self.weights):
            grid[i], likelihood = update(grid[i], observation)
            risks[i] = core.state_target_probability(grid[i])
            evidence.append(weight*likelihood)
        if self.route == 'adaptive':
            total = sum(evidence)
            self.weights = [v/total for v in evidence]


def fly(world, supplied, route):
    planner = Planner(supplied, route)
    log = []
    while (i := planner.choose()) is not None:
        z = tuple(core.observe(world, i, planner.visits[i], channel) for channel in (0, 1))
        log.append((i, z))
        planner.record(i, z)
    energy = planner.energy + core.move_energy(core.dist(planner.location, HOME))
    if energy + core.RESERVE_WH > BUDGET + 1e-9:
        raise RuntimeError('Return reserve violated')
    return log, energy, planner.weights


def confirm(log, prior):
    """Offline replay from scratch. The route and log remain fixed."""
    beliefs = {}
    for i, z in log:
        beliefs[i], _ = update(beliefs.get(i, prior[i]), z)
    return {i for i,b in beliefs.items()
            if core.state_target_probability(b) >= core.CONFIRM_THRESHOLD}


def study(trials=TRIALS, seed=BASE_SEED, routes=ROUTES):
    for group, level in enumerate(core.DIFFICULTIES):
        for j in range(trials):
            key = seed + 100003*group + 17*j
            world = core.make_scenario(key, level)
            truth = {i for i,v in enumerate(world.targets) if v}
            for orientation, mapping in SHIFTS.items():
                supplied = tuple(BASE[i] for i in mapping)
                for route in routes:
                    log, energy, weights = fly(world, supplied, route)
                    seen = {i for i,z in log}
                    row = dict(seed=key, level=level, orientation=orientation, route=route,
                               targets=len(truth), seen=len(seen), targets_seen=len(seen & truth),
                               energy_wh=round(energy,6),
                               final_supplied_weight=round(weights[0],6) if route.startswith('adaptive') else '')
                    for label,prior in [('flat',[FLAT]*len(CELLS)),('supplied',supplied)]:
                        hits = confirm(log, prior)
                        row[label+'_tp'] = len(hits & truth)
                        row[label+'_fp'] = len(hits - truth)
                    yield row


def interval(groups):
    """Paired resampling within each difficulty stratum, one value per world."""
    rng = random.Random(7141)
    n = sum(map(len,groups))
    draws = sorted(sum(sum(rng.choices(g,k=len(g))) for g in groups)/n for _ in range(2000))
    return round(draws[49],2), round(draws[1949],2)


def summarize(rows, routes=ROUTES):
    for orientation in SHIFTS:
        for route in routes:
            comparison = route.removesuffix('_gate') if route.endswith('_gate') else 'supplied'
            ref = {r['seed']:r for r in rows
                   if r['orientation']==orientation and r['route']==comparison}
            group = [r for r in rows if r['orientation']==orientation and r['route']==route]
            usable = [r for r in group if r['targets']]
            def percent(field):
                return round(100*mean(r[field]/r['targets'] for r in usable),2)
            diffs = [[100*(r['flat_tp']-ref[r['seed']]['flat_tp'])/r['targets']
                      for r in usable if r['level']==level] for level in core.DIFFICULTIES]
            lo,hi = interval(diffs)
            yield dict(orientation=orientation,route=route,reference=comparison,worlds=len(group),nonempty=len(usable),
                       seen_pct=percent('targets_seen'),flat_recall_pct=percent('flat_tp'),
                       flat_false=sum(r['flat_fp'] for r in group),
                       supplied_recall_pct=percent('supplied_tp'),
                       supplied_false=sum(r['supplied_fp'] for r in group),
                       delta_pp=round(mean(v for g in diffs for v in g),2),
                       low_pp=lo, high_pp=hi,mean_wh=round(mean(r['energy_wh'] for r in group),3))


def export(prefix, seed, routes):
    records = list(study(seed=seed, routes=routes))
    for name, rows in [('replay',records), ('summary',list(summarize(records, routes)))]:
        with (Path(__file__).parent/'output'/f'{prefix}_{name}.csv').open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


if __name__=='__main__':
    export('map', BASE_SEED, ROUTES)
    export('gate', SECOND_SEED, FOLLOW_UP)
