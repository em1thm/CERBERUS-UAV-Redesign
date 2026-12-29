"""Independent checks on the published tables and a paired power-error replay."""
import csv
import gzip
import math
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'search-v03'))
import warning as w


def read(path):
    file = ROOT/path
    with (gzip.open(file,'rt') if file.suffix=='.gz' else file.open()) as f:
        return list(csv.DictReader(f))


def require(ok, context):
    if not ok:
        raise ValueError(context)


def audit():
    motors = read('02-engineering-2026/data/mn3110_kv700_4s_p12x4.csv')
    require(len(motors)==5,'motor curve')
    for row in motors:
        require(abs(float(row['current_a'])*14.8-float(row['power_w'])) < 1e-8,row)
    modes = read('mechanics/modes.csv')
    require(len(modes)==108,'mode count')
    gap = min(abs(float(x['hover_rpm'])/60-float(x['first_Hz'])) for x in modes)
    require(round(gap,2)==2.94,gap)
    arms = read('mechanics/arm.csv')
    require(len(arms)==72,'arm count')
    inertia = math.pi*(22**4-20**4)/64
    for a in arms:
        length = 450-float(a['root_radius_mm'])
        force = float(a['mass_g'])*9.81/8000
        k = math.inf if a['K_Nm_rad']=='rigid' else float(a['K_Nm_rad'])
        displacement = force*length**3/(3000*float(a['effective_E_GPa'])*inertia)
        displacement += force*length**2/(1000*k)
        require(abs(displacement-float(a['total_mm'])) < 1e-6,a)
    runs = read('search-v03/output/warning.csv.gz')
    require(len(runs)==19440,'warning count')
    for row in runs:
        t = float(row['departure_s'])
        fast = max(0., float(row['onset_s'])-t)
        distance = float(row['distance_m'])
        duration = min(distance,1.5*fast)/1.5 + max(0,distance-1.5*fast)/1.25
        looks = int(row['steps'])*4
        energy = (looks*486.0999364+(t-looks+duration)*532.70993)/3600
        require(abs(energy+float(row['margin_wh'])-17) < 1e-6, row)
    print('5 motor points, 108 modes, 72 static cases and 19440 mission ledgers checked')
    return {(int(x['seed']),x['orientation'],x['route']):x for x in runs
            if x['policy']=='window10' and x['onset_s']=='115'}


def stress(reference):
    for allowance in (1.,1.01):
        for alarm in (105.,115.):
            results = []
            for (seed, orientation, route), row in reference.items():
                world = w.m.core.make_scenario(seed,row['level'])
                prior = tuple(w.s.BASE[i] for i in w.s.SHIFTS[orientation])
                truth = {i for i,v in enumerate(world.targets) if v}
                log = w.search(world,prior,route,alarm,10,power_factor=allowance)
                metrics = w.evaluate(log,115,truth)
                if allowance==1 and alarm==105:
                    require(abs(metrics['margin_wh']-float(row['margin_wh']))<1e-6,row)
                results.append((17-metrics['margin_wh'],metrics['steps'],
                                metrics['correct']/len(truth), metrics['false']))
            require(len(results)==360,'matched count')
            for actual in (1.,1.001,1.005,1.01,1.02):
                margins = [17-actual*x[0] for x in results]
                yield dict(planning_factor=allowance, warning_lead_s=115-alarm,
                           actual_factor=actual, routes=len(results),
                           below_reserve=sum(v < -1e-9 for v in margins),
                           minimum_margin_wh=min(margins), mean_steps=mean(x[1] for x in results),
                           recall_pct=100*mean(x[2] for x in results), false_total=sum(x[3] for x in results))


if __name__=='__main__':
    table = list(stress(audit()))
    (ROOT/'validation/power_audit.csv').write_bytes(w.m.csv_bytes(table))
