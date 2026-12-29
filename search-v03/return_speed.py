"""Compare three return allowances on the high-power routes from mission.py."""
from statistics import mean
import gzip
import math

import mission as m

s = m.search
SPEED = m.core.SPEED_MPS
FLOOR = 1.5
POLICIES = ('nominal', 'fixed', 'distance')
SPEEDS = (2.0, 1.75, 1.5, 1.25, 1.0)
PROFILE = m.HIGH
LIMIT = s.BUDGET - m.core.RESERVE_WH
EPS = 1e-9


def allowances(policy, floor=FLOOR):
    """Fixed adds the largest extra cost to every nominal return."""
    if not 0 < floor <= SPEED:
        raise ValueError('Expected a positive speed at or below cruise')
    _, nominal = m.tables(PROFILE)
    if policy == 'nominal':
        return nominal
    if policy == 'fixed':
        pad = max(nominal) * (SPEED / floor - 1)
        return tuple(x + pad for x in nominal)
    if policy == 'distance':
        return tuple(x * SPEED / floor for x in nominal)
    raise ValueError(policy)


def audit(log, bill):
    """Find the minimum speed that protects reserve at every possible abort."""
    position = s.HOME
    spent = worst = final = 0.0
    for index, _ in log:
        cell = s.POSITION[index]
        spent += PROFILE.travel(position, cell) + PROFILE.look
        if spent >= LIMIT:
            raise ArithmeticError('No budget left for return')
        final = math.dist(cell, s.HOME)*PROFILE.travel_w / (3600*(LIMIT-spent))
        worst = max(worst, final)
        position = cell
    if abs(spent + bill['return_wh'] + bill['remaining_wh'] - s.BUDGET) > EPS:
        raise ArithmeticError('Route ledger mismatch')
    return final, worst


def margin(bill, speed):
    if not speed > 0:
        raise ValueError('Expected a positive speed')
    return bill['margin_wh'] - bill['return_wh'] * (SPEED/speed - 1)


def runs(trials=m.TRIALS):
    costs = {p: allowances(p) for p in POLICIES}
    for group, level in enumerate(m.core.DIFFICULTIES):
        for j in range(trials):
            seed = m.SEED + 100003*group + 17*j
            world = m.core.make_scenario(seed, level)
            truth = {i for i, value in enumerate(world.targets) if value}
            for orientation in m.MAPS:
                supplied = tuple(s.BASE[i] for i in s.SHIFTS[orientation])
                for route in m.ROUTES:
                    prior = supplied if route == 'supplied' else [s.FLAT]*len(s.CELLS)
                    for policy, returns in costs.items():
                        log, bill = m.fly(world, supplied, route, PROFILE, return_costs=returns)
                        final, worst = audit(log, bill)
                        hits = s.confirm(log, prior)
                        yield dict(seed=seed, level=level, orientation=orientation,
                                   route=route, policy=policy, steps=len(log),
                                   correct=len(hits & truth), targets=len(truth),
                                   false=len(hits-truth), final_min_mps=final,
                                   any_abort_min_mps=worst, **bill)


def summary(rows):
    for orientation in m.MAPS:
        for route in m.ROUTES:
            for policy in POLICIES:
                cases = [r for r in rows if (r['orientation'], r['route'], r['policy'])
                         == (orientation, route, policy)]
                recall = [r['correct']/r['targets'] for r in cases if r['targets']]
                for speed in SPEEDS:
                    margins = [margin(r, speed) for r in cases]
                    yield dict(orientation=orientation, route=route, policy=policy,
                               return_mps=speed, runs=len(cases),
                               below_reserve=sum(x < -EPS for x in margins),
                               any_abort_below=sum(r['any_abort_min_mps'] > speed+EPS for r in cases),
                               min_margin_wh=min(margins),
                               mean_steps=mean(r['steps'] for r in cases),
                               mean_recall_pct=100*mean(recall) if recall else None,
                               false_total=sum(r['false'] for r in cases))


if __name__ == '__main__':
    out = m.ROOT/'output'
    out.mkdir(exist_ok=True)
    rows = list(runs())
    (out/'return_speed.csv.gz').write_bytes(gzip.compress(m.csv_bytes(rows), mtime=0))
    (out/'return_summary.csv').write_bytes(m.csv_bytes(list(summary(rows))))
