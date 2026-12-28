"""Optional plot. Regenerate output/mission.csv.gz first."""
import csv
import gzip
from pathlib import Path
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with gzip.open(root/'output/mission.csv.gz','rt') as f:
    rows = list(csv.DictReader(f))
ink, red, blue = '#172D37', '#A94322', '#176D78'
fig, ax = plt.subplots(figsize=(9,4.1))
fig.subplots_adjust(left=.1,right=.955,top=.73,bottom=.19)
fig.text(.04,.90,'Energy left after the return leg',color=ink,size=17,weight='bold')
fig.text(.04,.815,'Travel propulsion 10% above nominal in both replays',size=11,color=ink)
ax.axhline(0, color=ink,lw=1)
for profile, color, title, y in [('travel_high',blue,'Higher cost in plan',.80),
                                  ('sleeve1600',red,'Nominal plan',-.63)]:
    margins = sorted(float(r['high_replay_margin_wh']) for r in rows if r['profile']==profile)
    under = sum(v < -1e-9 for v in margins)
    ax.plot(range(1,len(margins)+1),margins,lw=2.3,color=color)
    ax.text(22 if y>0 else 118,y,f'{title}   /   {under} below reserve',color=color,size=11)
ax.set_xlim(0,len(margins))
ax.set_xticks([1,90,180,270,360])
ax.set_ylim(-.8,max(1,max(float(r['high_replay_margin_wh']) for r in rows
                           if r['profile']=='travel_high')+.1))
ax.text(7,.18,'3 Wh reserve',color=ink,size=10)
ax.set_ylabel('Margin  /  Wh',color=ink,labelpad=8)
ax.set_xlabel('Route rank, sorted separately for each plan',color=ink,labelpad=7)
ax.tick_params(length=0,colors=ink,labelsize=10)
ax.spines[:].set_visible(False)
ax.set_axisbelow(True)
ax.grid(axis='y',color='#E2E6E7')
fig.savefig(root/'mission.png',dpi=165)
