"""Plot the two observed cutoffs using independent contact queries only."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
x=pd.read_csv(HERE/'pressure.csv')
x=x[(x.method=='new')&x.expected&(x.gap_mm<=.12)].copy()
x['ratio']=x.thickness_mm/(x.weld_mm*100.)
x['failed']=x.miss|x.wrong_place
fig,axes=plt.subplots(1,2,sharex=True,sharey=True,figsize=(11.2,4.9),layout='constrained')
for ax,(gap,title,threshold) in zip(axes,[(0.,'Touching',.625),(.12,'0.12 mm clearance',1.)]):
    z=x[x.gap_mm==gap]
    for value,color,marker,text in [(False,'#16755f','o','Correct contact'),(True,'#b5411b','x','Miss or deeper shelf')]:
        w=z[z.failed==value]
        ax.scatter(w.ratio,w.first_mm,s=27,c=color,marker=marker,alpha=.82,lw=1.25,label=text)
    ax.axvline(threshold,ls='--',lw=1.2,color='#213b54')
    ax.text(threshold+.035, .955, 'Probe distance' if not gap else 'Straightening threshold',
            transform=ax.get_xaxis_transform(),fontsize=9,va='top',color='#213b54')
    ax.set_title(f'{title}     /     {z.failed.sum()} failures in {len(z)} queries')
    ax.set_xlabel('Lip thickness / strip width limit')
    ax.set_xlim(0,2.6)
    ax.set_ylim(0,24.)
    ax.grid(alpha=.16)
    ax.spines[['top','right']].set_visible(False)
axes[0].set_ylabel('First eligible depth (mm)')
fig.legend(*axes[0].get_legend_handles_labels(),ncol=2,frameon=False,loc='outside upper center')
fig.savefig(HERE/'incidence.png',dpi=140)
