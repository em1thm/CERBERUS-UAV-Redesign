"""Render the follow-up figure. Requires matplotlib. Values come from the CSV."""
import csv
from pathlib import Path
import matplotlib.pyplot as plt

root = Path(__file__).parent
with (root/'output/gate_summary.csv').open() as f:
    rows = {(r['orientation'],r['route']):r for r in csv.DictReader(f)}
ink, accent, muted = '#142B3F','#007065','#486071'
fig=plt.figure(figsize=(10,5),facecolor='white')
def label(x,y,s,size=11,color=ink,bold=False,ha='left'):
    fig.text(x,y,s,color=color,weight='bold' if bold else 'normal',size=size,ha=ha,va='center')
label(.045,.93,'CERBERUS     /     ADAPTIVE RANKING                                        150 PAIRED WORLDS',10,accent,True)
label(.045,.837,'When should the drone stop checking a cell?',20,ink,True)
label(.045,.752,'Mean recall with a uniform final verifier. The route planner uses the same map hypotheses in both runs.',10.5,muted)
label(.045,.65,'Map supplied',10,muted,True)
label(.266,.65,'●   Map-based stop',10,ink,True)
label(.475,.65,'●   Verifier-based stop',10,accent,True)
label(.855,.65,'Gain in points',10,muted,True,'center')
xmin,xmax=.239,.707
def xpos(x): return xmin + (xmax-xmin)*x/25
def line(x1,x2,y1,y2,c,w):
    fig.add_artist(plt.Line2D([x1,x2],[y1,y2],transform=fig.transFigure,color=c,lw=w,zorder=1))
for v in range(0,26,5):
    x=xpos(v)
    line(x,x,.218,.59,'#DAE5E8',.8)
    label(x,.173,f'{v}%',9,muted,False,'center')
for i,(k,n) in enumerate(zip(['aligned','mirror_x','mirror_y','shift_3'],
                            ['Aligned','Columns reversed','Rows reversed','Cyclic shift'])):
    y=.556-.098*i
    a,b=rows[k,'adaptive'],rows[k,'adaptive_gate']
    lo,hi = [float(r['flat_recall_pct']) for r in (a,b)]
    label(.045,y,n)
    line(xpos(lo),xpos(hi),y,y,'#95BCC1',3)
    for v,c,sign,ha in [(lo,ink,-1,'right'),(hi,accent,1,'left')]:
        label(xpos(v),y,'●',14,c,True,'center')
        label(xpos(v)+sign*.014,y,f'{v:.2f}',10,c,True,ha)
    label(.855,y,'+'+b['delta_pp'],12,accent,True,'center')
label(.045,.086,'20 Wh per run including a 3 Wh return reserve. The follow-up uses new scenarios and synthetic sensors.',10,muted)
label(.045,.044,'Read alongside false confirmations and the original map-based verifier comparison.',10,muted)
fig.savefig(root/'replay.png',dpi=170)
