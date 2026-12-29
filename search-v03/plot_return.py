"""Draw the realised final-return thresholds, including repeated worlds."""
from pathlib import Path
import csv
import gzip
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
with gzip.open(root/'output/return_speed.csv.gz','rt') as f:
    rows = list(csv.DictReader(f))
ink, paper = '#192f31', '#faf9f4'
fig,ax = plt.subplots(figsize=(10,4.45),facecolor=paper)
fig.subplots_adjust(left=.093,right=.95,top=.69,bottom=.155)
ax.set_facecolor(paper)
fig.text(.045,.86,'When does the return use up the reserve?',size=21,family='serif',color=ink)
fig.text(.045,.775,'Routes below 3 Wh after return   /   360 paired runs per plan',color=ink,size=11)
ax.axvline(1.5,lw=1,ls='--',color=ink)
ax.text(1.51,346,'1.5 m/s design speed',size=10,color=ink)
for key, name, color, pos in [('nominal','Cruise estimate','#ae411b',.095),
                              ('distance','Distance allowance','#14615c',.35),
                              ('fixed','Fixed allowance','#655488',.64)]:
    limits=sorted(float(r['final_min_mps']) for r in rows if r['policy']==key)
    ax.step([0.0]+limits+[2.0],[len(limits)]+list(reversed(range(len(limits))))+[0],
            where='post',lw=2.1,color=color)
    fig.text(pos,.03,'━  '+name,color=color,size=11)
ax.set_xlim(1,2)
ax.set_ylim(-12,375)
ax.set_yticks([0,90,180,270,360])
ax.set_xticks([1,1.25,1.50,1.75,2],['1.00','1.25','1.50','1.75','2.00 m/s'])
ax.spines[:].set_visible(False)
ax.tick_params(length=0,pad=7,colors=ink)
ax.grid(axis='y',color='#d9ddd6',lw=.8)
ax.set_axisbelow(True)
fig.savefig(root/'return-speed.png',dpi=150)
