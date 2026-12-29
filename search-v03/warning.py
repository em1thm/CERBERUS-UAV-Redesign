"""A step change in return speed with an alert read at observation boundaries."""
from functools import lru_cache
import gzip
import math
from statistics import mean

import return_speed as r
from return_speed import m, s

SEED = 8031261
SLOW = 1.25
ONSET = (85, 95, 105, 115, 125, 135)
LEADS = {'ignore': None, 'react': 0, 'lead5': 5, 'lead10': 10,
         'lead20': 20, 'always': math.inf,
         'window10': 10, 'window20': 20, 'missed10': 0}
NORMAL = r.allowances('distance')
CAUTIOUS = r.allowances('distance', SLOW)


def home_seconds(distance, departed, onset):
    """The direct leg may straddle the change. Time is in seconds from launch."""
    if min(distance, departed, onset) < 0:
        raise ValueError('Negative time or distance')
    early = min(distance / r.FLOOR, max(0., onset-departed))
    return early + max(0., distance - early*r.FLOOR)/SLOW


@lru_cache(maxsize=256)
def window_costs(position, horizon):
    """The next action consumes part of the guaranteed normal-speed interval."""
    if horizon <= 0:
        return CAUTIOUS
    result = []
    for cell in s.POSITION:
        action_s = math.dist(position, cell)/r.SPEED + m.core.OBSERVE_SECONDS
        seconds = home_seconds(math.dist(cell, s.HOME), action_s, horizon)
        result.append(seconds*r.PROFILE.travel_w/3600)
    return tuple(result)


def search(world, supplied, route, alert_at, horizon=0, *, power_factor=1.):
    """The planner sees an alert only when it arrives, never the future onset."""
    if not math.isfinite(power_factor) or power_factor < 1:
        raise ValueError('Expected a finite power allowance of at least one')
    # Scale all variable energy, leaving the fixed 3 Wh reserve untouched.
    extra = r.LIMIT * (1 - 1/power_factor)
    def budget(costs):
        return tuple(v + extra for v in costs) if extra else costs

    costs, _ = m.tables(r.PROFILE)
    planner = s.Planner(supplied, route, costs=costs, returns=budget(NORMAL))
    elapsed = 0.
    log = []
    alerted = None
    while True:
        if elapsed >= alert_at and alerted is None:
            planner.returns = budget(CAUTIOUS)
            alerted = elapsed
        if horizon and alerted is None:
            planner.returns = budget(window_costs(planner.location, horizon))
        cell = planner.choose()
        if cell is None:
            break
        elapsed += math.dist(planner.location, s.POSITION[cell])/r.SPEED
        elapsed += m.core.OBSERVE_SECONDS
        z = tuple(m.core.observe(world, cell, planner.visits[cell], c) for c in (0, 1))
        planner.record(cell, z)
        log.append((cell, z))
    bill = m.ledger(log, r.PROFILE)
    if abs(bill['movement_wh']+bill['observation_wh']-planner.energy) > r.EPS:
        raise ArithmeticError('Action ledger mismatch')
    prior = supplied if route == 'supplied' else [s.FLAT]*len(s.CELLS)
    return dict(steps=len(log), departure_s=elapsed, first_read_s=alerted,
                distance_m=math.dist(planner.location, s.HOME),
                spent_wh=planner.energy, reports=s.confirm(log, prior))


def evaluate(plan, onset, truth):
    duration = home_seconds(plan['distance_m'], plan['departure_s'], onset)
    margin = r.LIMIT - plan['spent_wh'] - duration*r.PROFILE.travel_w/3600
    reports = plan['reports']
    return dict(steps=plan['steps'], departure_s=plan['departure_s'],
                first_read_s=plan['first_read_s'], distance_m=plan['distance_m'],
                spent_wh=plan['spent_wh'], home_s=duration, margin_wh=margin,
                correct=len(reports & truth), false=len(reports-truth))


def runs(trials=m.TRIALS):
    for group, level in enumerate(m.core.DIFFICULTIES):
        for j in range(trials):
            seed = SEED + 100003*group + 17*j
            world = m.core.make_scenario(seed, level)
            truth = {i for i, x in enumerate(world.targets) if x}
            for orientation in m.MAPS:
                supplied = tuple(s.BASE[i] for i in s.SHIFTS[orientation])
                for route in m.ROUTES:
                    # For a given alert time the planner sees the same information
                    # even if the later physical slowdown occurs at different times.
                    plans = {}
                    for onset in ONSET:
                        for name, lead in LEADS.items():
                            alarm = math.inf if lead is None else max(0., onset-lead)
                            horizon = {'window10': 10, 'window20': 20, 'missed10': 10}.get(name, 0)
                            key = (alarm, horizon)
                            if key not in plans:
                                plans[key] = search(world, supplied, route, alarm, horizon)
                            yield dict(seed=seed, level=level, orientation=orientation, route=route,
                                       onset_s=onset, policy=name, targets=len(truth),
                                       **evaluate(plans[key], onset, truth))


def summary(rows):
    for onset in ONSET:
        for policy in LEADS:
            cases = [x for x in rows if x['onset_s']==onset and x['policy']==policy]
            timely = [x for x in cases if x['first_read_s'] is not None]
            active = [x for x in cases if x['targets']]
            yield dict(onset_s=onset, policy=policy, cases=len(cases),
                       alert_read=len(timely),
                       read_before_change=sum(x['first_read_s'] < onset for x in timely),
                       departure_before_change=sum(x['departure_s'] < onset for x in cases),
                       below_reserve=sum(x['margin_wh'] < -r.EPS for x in cases),
                       min_margin_wh=min(x['margin_wh'] for x in cases),
                       mean_looks=mean(x['steps'] for x in cases),
                       mean_recall_pct=100*mean(x['correct']/x['targets'] for x in active),
                       false_total=sum(x['false'] for x in cases))


if __name__ == '__main__':
    out = m.ROOT/'output'
    out.mkdir(exist_ok=True)
    records = list(runs())
    (out/'warning.csv.gz').write_bytes(gzip.compress(m.csv_bytes(records), mtime=0))
    (out/'warning_summary.csv').write_bytes(m.csv_bytes(list(summary(records))))
