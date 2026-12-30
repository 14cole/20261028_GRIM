"""Render the 2.95 GHz example using only the archived angular data."""
import csv
from pathlib import Path
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
root=Path(__file__).resolve().parent
with (root/'fixed/angles.csv').open() as src:
    rows=[r for r in csv.DictReader(src) if (r['case'],r['GHz'],r['pol'],r['unit'],r['density'])==('E','2.95','HH','meters','1')]
def column(method,key='db'):
    return np.array([float(r[key]) for r in sorted(rows,key=lambda r:float(r['angle'])) if r['method']==method])
x=column('one','angle'); y=column('one')
depth=-column('one','depth')
assert np.array_equal(x,np.arange(0,181,5)) and np.array_equal(x[y>3],[0,5,10,170,175,180])
navy='#142f46'; muted='#415f71';red='#b53b25';blue='#336eab';green='#007b69'
mpl.rcParams.update({'font.family':'DejaVu Sans','text.color':navy,'axes.labelcolor':navy,'xtick.color':muted,'ytick.color':muted,'font.size':10.5})
fig=plt.figure(figsize=(11.2,7.25),facecolor='white')
fig.text(.081,.936,'The intact drawing changes the seam difference',fontsize=20,weight='bold')
fig.text(.081,.888,'0.1 mm × 4 mm filled seam   /   2.95 GHz   /   HH   /   620 mm × 95 mm metal panel',fontsize=12,color=muted)
a=fig.add_axes([.081,.465,.88,.295]); b=fig.add_axes([.081,.167,.88,.195])
for ax in [a,b]:
    ax.spines[:].set_visible(False); ax.set_xlim(-2,182)
    ax.set_xticks(np.arange(0,181,15));ax.tick_params(length=0,pad=6,labelsize=10)
    ax.grid(axis='y',lw=.85,color='#dbe4e9');ax.set_axisbelow(True)
a.set_ylim(-.23,4.69);a.set_yticks([0,1,2,3,4]);a.set_xticklabels([])
a.axhspan(3,5,color='#fef0ea',zorder=-5)
a.axhline(3,ls=(0,(5,4)),color=red,lw=1.2)
a.text(89,3.32,'3 dB target',color=red,ha='center',fontsize=10)
a.text(-2,4.85,'Excess level over the reference (dB)',fontsize=11,weight='bold')
a.plot(x,y,color=red,lw=2.3,label='One intact edge')
a.plot(x,column('fixed'),color=blue,ls=(0,(4,2)),lw=2.1,label='Both mouth vertices')
a.plot(x,column('lip32'),color=green,lw=2.6,label='Both vertices and finer lip panels')
a.legend(loc='lower left',bbox_to_anchor=(-.01,1.17),ncol=3,frameon=False,columnspacing=2.0,handlelength=2.3)
a.annotate('+4.17 dB at 175°',xy=(175,y[-2]),xytext=(145,4.0),ha='center',weight='bold',fontsize=10,color=red,arrowprops=dict(arrowstyle='-',color=red,lw=.8))
b.set_ylim(-45,4);b.set_yticks([-40,-30,-20,-10,0])
b.text(-2,7.7,'Reference difference relative to its peak (dB)',fontsize=11,weight='bold')
b.plot(x,depth,color=navy,marker='o',lw=1.9,ms=3)
b.xaxis.set_major_formatter(FuncFormatter(lambda n,pos:str(int(n))+'°'))
for ax,v in [(a,y),(b,depth)]:
    ax.scatter(x[y>3],v[y>3],s=44,facecolor=red,edgecolor='white',linewidth=1.0,zorder=5)
fig.text(.081,.070,'Red dots mark the six one-edge misses. Finer lip panels held the error below 0.022 dB on this cut.',fontsize=11,weight='bold')
fig.text(.081,.027,'Angle runs from 0° to 180° in 5° steps. The two independent references agree within 0.021 dB.',fontsize=10,color=muted)
fig.savefig(root/'seams.png',dpi=142)
