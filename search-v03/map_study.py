"""Paired prior map stress test. Run from search-v03 with Python 3.10+."""
import csv
from pathlib import Path
from statistics import mean
from cerberus_v03 import GRID, DIFFICULTIES, make_scenario, run_search

ROOT = Path(__file__).resolve().parent
POLICIES = ('probability', 'cerberus')
MAPS = {
    'aligned': tuple(range(GRID**2)),
    'mirror_x': tuple(r*GRID + GRID-1-c for r in range(GRID) for c in range(GRID)),
    'mirror_y': tuple(r*GRID + c for r in reversed(range(GRID)) for c in range(GRID)),
}

def run(trials=30, seed=20261228):
    for group, difficulty in enumerate(DIFFICULTIES):
        for i in range(trials):
            sid = group*trials + i
            key = seed + sid*8191
            world = make_scenario(key, difficulty)
            for name, mapping in MAPS.items():
                for policy in POLICIES:
                    result,_ = run_search(world,policy,20,difficulty,sid,prior_map=mapping)
                    if not result.safe_return:
                        raise RuntimeError(f'Reserve violation: {key}, {name}, {policy}')
                    yield dict(seed=key,difficulty=difficulty,map=name,policy=policy,
                               targets=result.actual_targets,correct=result.correct_confirmations,
                               false=result.false_confirmations,energy_wh=result.energy_wh,
                               recall=result.recall if result.actual_targets else '')

def summarize(rows):
    for name in MAPS:
        paired = {}
        for policy in POLICIES:
            subset = [r for r in rows if r['map']==name and r['policy']==policy]
            scores = {r['seed']:r['recall'] for r in subset if r['recall']!=''}
            paired[policy] = scores
            print(name, policy, len(scores), round(100*mean(scores.values()),3),
                  sum(r['false'] for r in subset),round(mean(r['energy_wh'] for r in subset),4))
        base, candidate = paired.values()
        assert candidate.keys()==base.keys()
        diff = [candidate[k]-base[k] for k in base]
        print('wins/ties/losses',sum(d>0 for d in diff),diff.count(0),sum(d<0 for d in diff))

if __name__ == '__main__':
    rows = list(run())
    summarize(rows)
    with (ROOT/'output/map_study.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
