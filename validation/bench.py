"""Analyse an unpowered arm test. Only numeric rows from the frozen schedule are accepted."""
import csv
import math
import sys
from statistics import mean, stdev
from pathlib import Path

ROOT = Path(__file__).parent
FIELDS = ('mount','order','nominal_N','force_N','span_mm','flag_mm','tip_mm',
          'root_mm','flag_tip_mm','return_error_mm','u_sys_mm')
SCHEDULE = [(m,i,f) for m in range(1,6) for i,f in enumerate(
    ((1,2,3) if m%2 else (2,1,3)),1)]


def predict(force, span):
    inertia = math.pi*(22**4-20**4)/64
    return force*span**3/(3*70000*inertia)


def assess(errors, systematic, tolerance):
    bias = mean(errors)
    uncertainty = 2*math.hypot(stdev(errors)/math.sqrt(len(errors)), max(systematic))
    verdict = ('within' if abs(bias)+uncertainty<=tolerance else
               'outside' if abs(bias)-uncertainty>tolerance else 'unresolved')
    return bias, uncertainty, verdict


def analyse(rows):
    if len(rows)!=len(SCHEDULE):
        raise ValueError('Expected five remounts with three readings each')
    data = {}
    for row in rows:
        if set(row)!=set(FIELDS):
            raise ValueError('Unexpected columns')
        m,i,f,force,span,flag,tip,root,arm,drift,u = values = [float(row[k]) for k in FIELDS]
        key = (m,i,f)
        if key not in SCHEDULE or key in data or not all(map(math.isfinite,values)):
            raise ValueError('Unexpected, duplicate or nonfinite observation')
        if abs(force-f)>.02 or abs(span-340)>1 or abs(flag-100)>.5 or u<=0 or abs(drift)>.01:
            raise ValueError('Load, geometry, uncertainty or zero return outside protocol')
        joint = (arm-root)*span/flag
        data[key] = (force,span,tip-root,joint,u)
    errors, tube, systematic = [], [], []
    for m in range(1,6):
        a,b,hold = [data[k] for k in SCHEDULE if k[0]==m]
        if max(a[1],b[1],hold[1])-min(a[1],b[1],hold[1])>1e-6:
            raise ValueError('Span must be fixed within a mount')
        slope = sum(r[0]*r[3] for r in (a,b))/sum(r[0]**2 for r in (a,b))
        force,span,tip,joint,_ = hold
        beam = predict(force,span)
        errors.append(tip-beam-force*slope)
        tube.append(tip-joint-beam)
        systematic.append(max(r[4] for r in (a,b,hold)))
    return {'held_out_tip_mm':assess(errors,systematic,.030),
            'isolated_tube_mm':assess(tube,systematic,.030)}


if __name__ == '__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Usage: python validation/bench.py completed.csv')
    with Path(sys.argv[1]).open(newline='', encoding='utf-8-sig') as f:
        results = analyse(list(csv.DictReader(f)))
    for key,(bias,u,decision) in results.items():
        print(f'{key}: mean residual {bias:+.6f}, U {u:.6f}, {decision}')
