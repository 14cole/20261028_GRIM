"""Distances tested in the 1 mm lip experiment, measured from the upper rim."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from pathlib import Path
import numpy as np
import pandas as pd
here=Path(__file__).resolve().parent
q=pd.read_csv(here/'gaps.csv')
single=q.query("method=='base' and kind=='thin' and gap_mm==0").iloc[0]
double=q.query("method=='ribbon' and kind=='stacked' and gap_mm==0.085").iloc[0]
ray=q.query("method=='ray' and kind=='stacked' and gap_mm==0.085").iloc[0]
fig,panels=plt.subplots(2,1,figsize=(10,5.8),sharex=True,layout='constrained')
for j,ax in enumerate(panels):
    row=[single,double][j]
    ax.axhspan(0,row.play_mm,color='#e5eff8',zorder=-2)
    ax.hlines(row.play_mm,0,14,ls=':',color='#285e93',lw=1.5)
    ax.text(.3,row.play_mm+.019,'Joint play',color='#285e93',fontsize=10)
    ax.axvline(row.cutoff_mm,ls='--',color='#55596b')
    ax.text(row.cutoff_mm+.11,.40,'12.5 mm\ncutoff',color='#404352',va='top',fontsize=10,bbox=dict(fc='white',ec='none',pad=1.5))
    ax.add_patch(Rectangle((row.expected_mm,row.gap_mm),1.,.5,fc='#167659',ec='#105f42',lw=1.5))
    ax.text(row.expected_mm+.5,.36,'First lip',c='white',rotation=90,ha='center',va='center')
    if j==0:
        ax.set_title('Touching shelf   /   The doubling probes skip the entire contact',loc='left',fontsize=12)
        x=single.play_mm*.25*2**np.arange(8)
        ax.scatter(x,np.zeros_like(x),color='#c74918',marker='o',zorder=5)
        ax.vlines(x[-2:],0,single.play_mm,ls='-.',color='#c74918',lw=1)
        for t in x[-2:]:
            ax.text(t,.035,f'{t:.2f}',color='#af431a',ha='center',bbox=dict(fc='#e5eff8',ec='none',pad=1))
        ax.text(.3,.085,'Distances probed (mm)',color='#af431a')
    else:
        ax.set_title('Stacked shelves   /   The ray passes under the first lip and reaches the second',loc='left',fontsize=12)
        ax.add_patch(Rectangle((ray.found_mm,0.),3.,.5,fc='#6c7184',ec='#53596b',lw=1.5))
        ax.text(ray.found_mm+.8,.25,'Second\nshelf',ha='center',va='center',color='white')
        ax.annotate('',(ray.found_mm,0),(0,0),arrowprops=dict(arrowstyle='-|>',lw=2,color='#c74918',mutation_scale=15))
        ax.annotate('0.085 mm gap',(row.expected_mm+.45,.041),(.33,.14),
                    arrowprops=dict(arrowstyle='->',color='#1b3e5e'),color='#1b3e5e')
        ax.set_xlabel('Distance along face from upper rim (mm)')
    ax.set_ylim(-.05,.47)
    ax.set_xlim(0.,14.)
    ax.set_ylabel('Normal gap (mm)')
    ax.spines[['top','right']].set_visible(False)
    ax.set_yticks([0,.1,.2,.3,.4])
    ax.axhline(0,lw=1,color='#223548',zorder=-1)
fig.savefig(here/'geometry.png',dpi=125)
