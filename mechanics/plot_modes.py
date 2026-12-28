"""Plot the frequency ranges from the saved modal sweep."""
from pathlib import Path
import csv
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

folder=Path(__file__).parent
with (folder/'modes.csv').open() as f:
    rows=list(csv.DictReader(f))
ink,blue,red='#203545','#305eb1','#b84224'
fig,ax=plt.subplots(figsize=(9,3.7))
fig.subplots_adjust(left=.235,right=.95,bottom=.21,top=.73)
fig.text(.045,.855,'A stiffer joint moves the first mode closer to shaft speed',fontsize=17,
         fontfamily='DejaVu Serif',color=ink)
fig.text(.045,.776,'Single-arm model    /    36 cases per support condition    /    frequencies in Hz',
         fontfamily='monospace',fontsize=9,color=ink)
for y,key in enumerate(['1000','5000','rigid','shaft']):
    a=([float(r['first_Hz']) for r in rows if r['K_Nm_rad']==key] if y<3 else
       [float(r['shaft_Hz']) for r in rows])
    lo,hi=min(a),max(a)
    color=blue if y<3 else red
    ax.plot([lo,hi],[y,y],lw=3,color=color,marker='|',ms=12,mew=1.5)
    ax.text(lo-1.3,y,f'{lo:.1f}',ha='right',va='center',color=color)
    ax.text(hi+1.3,y,f'{hi:.1f}',ha='left',va='center',color=color)
ax.set(xlim=(20,93),ylim=(-.48,3.48))
ax.set_yticks(range(4),['1,000 N·m/rad','5,000 N·m/rad','Ideal clamp','Shaft at hover'])
ax.xaxis.set_major_locator(MultipleLocator(10))
ax.tick_params(length=0,colors=ink,pad=8)
ax.spines[:].set_visible(False)
ax.set_axisbelow(True)
ax.grid(axis='x',color='#e2e3e5',linewidth=.7)
fig.text(.045,.043,'Ranges show the parameter grid. Hover speed comes from interpolated bench data.',fontsize=9,color=ink)
fig.savefig(folder/'modes.png',dpi=165)
