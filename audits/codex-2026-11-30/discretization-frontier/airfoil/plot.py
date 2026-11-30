"""Plot the submitted mixed geometry and the measured grid representation errors."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from shapely.plotting import plot_polygon
from regions import regions
root=Path(__file__).resolve().parent
shapes,_,_=regions(root/'airfoil.geo')
fig=plt.figure(figsize=(9,6.0),layout='constrained')
gs=fig.add_gridspec(2,2,height_ratios=[.8,1.6])
ax=fig.add_subplot(gs[0,:])
for m,label,col in [(-1,'PEC','#465565'),(1,'Material 1','#e18d39'),(2,'Material 2','#1f9690')]:
    plot_polygon(shapes[m],ax=ax,facecolor=col,edgecolor=col,lw=.6,add_points=False)
    ax.plot([],[],lw=5,color=col,label=label)
ax.set_aspect('equal',adjustable='datalim')
ax.set_xlim(-.311,.012)
ax.set_yticks([-.01,0,.01])
ax.set_title('Submitted airfoil cross-section',loc='left',weight='bold')
ax.set(xlabel='x (m)',ylabel='y (m)')
ax.legend(ncol=3,loc='upper left',bbox_to_anchor=(.36,1.6),frameon=False)
for i,f in enumerate([5,15]):
    t=fig.add_subplot(gs[1,i])
    paths=[p for p in (root/'matrix').glob(f'{f}-*/run.json') if 'shift' not in str(p)]
    rows=sorted([json.loads(p.read_text()) for p in paths],key=lambda r:r['ppw'])
    for pol,marker,color in [('TE','o','#a6511d'),('TM','s','#006a78')]:
        t.plot([r['ppw'] for r in rows],[100*r['channels'][pol]['error_to_shipping'] for r in rows],marker=marker,label=pol,color=color)
    t.axhline(1,color='#6a7280',linestyle='--',linewidth=.9,label='1% discrepancy')
    t.set_yscale('log')
    t.set(ylim=(.7,125),xlabel='Grid points per free-space wavelength',xticks=[24,48,96,144])
    if i==0:t.set_ylabel('Difference (% of channel peak)')
    t.set_title(f'{f} GHz · 180 monostatic angles',loc='left',weight='bold',fontsize=11)
    t.grid(axis='y',which='both',alpha=.18)
    if i==0:t.legend(frameon=False,fontsize=8)
for a in fig.axes:
    a.spines[['top','right']].set_visible(False)
fig.savefig(root/'airfoil-grid.png',dpi=170)
