"""Optional figure regeneration with matplotlib."""
import csv
from pathlib import Path
from statistics import mean
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parent
with (root/'output/map_study.csv').open() as f:
    rows=list(csv.DictReader(f))
fig,ax=plt.subplots(figsize=(9,3.8),layout='constrained')
for i,(policy,label,color) in enumerate([('probability','Probability','#193A52'),('cerberus','CERBERUS','#00877D')]):
    values=[100*mean(float(r['recall']) for r in rows if r['policy']==policy and r['map']==name and r['recall']) for name in ('aligned','mirror_x','mirror_y')]
    bars=ax.bar([x+(i-.5)*.34 for x in range(3)],values,.32,color=color,label=label)
    ax.bar_label(bars,fmt='%.2f%%',padding=4)
ax.set_xticks(range(3),['Aligned','Columns reversed','Rows reversed'])
ax.set_ylim(0,49)
ax.set_ylabel('Mean target recall (%)')
ax.set_title('Sensitivity to map alignment   /   90 paired worlds',loc='left',weight='bold',size=15,color='#193A52')
ax.spines[:].set_visible(False)
ax.legend(frameon=False)
ax.grid(axis='y',color='#e2e9ed')
ax.set_axisbelow(True)
fig.savefig(root/'map-study.png',dpi=160)
