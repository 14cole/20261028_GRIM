"""Figure and Markdown table from instrumented, naturally painted runs."""
import csv
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

root = Path(__file__).parent


def read(name):
    with (root/('paint_'+name+'.csv')).open() as fp:
        return {r['action']:r for r in csv.DictReader(fp)}


def cell(r):
    return f"{float(r['seconds']):.3f} / {float(r['gap_s']):.3f} / {float(r['peak_MiB']):.0f}"


s,m,l = [read(name) for name in ['whole','small','large']]
names = ['Load .grim','Waterfall','Slider step','Composite','Coherent ISAR','Open Mask Cut','Finish Cut']
data = [s,m,l]
for key,title in zip(s,names):
    print('|',title,'|',' | '.join(cell(table[key]) for table in data),'|' if key!='mask_finish' else ' refused |')
fig,axes = plt.subplots(1,2,figsize=(11,4.7),layout='constrained',sharey=True)
y = np.arange(len(s))
for ax,k,title in zip(axes,['seconds','gap_s'],['Action to paint','Longest event-loop gap']):
    for i,(table,color,label) in enumerate(zip(data,['#315fad','#199383','#c5532d'],
                                                ['721 × 401 full','721 × 401 ±1 m','7200 × 2000 ±1 m'])):
        vals = [float(r[k]) for r in table.values()]
        ax.scatter(vals,y+(i-1)*.22,color=color,s=30,label=label)
    ax.set(xscale='log',title=title,xlabel='Seconds (log scale)',yticks=y,
           yticklabels=names)
    ax.grid(axis='x',alpha=.2,which='both')
from matplotlib.ticker import NullFormatter
for ax,vals in zip(axes,[[.1,.3,1,3,10,30,100],[.04,.08,.15,.3,.6]]):
    ax.set_xticks(vals,[str(v) for v in vals])
    ax.xaxis.set_minor_formatter(NullFormatter())
axes[0].invert_yaxis()
fig.legend(*axes[0].get_legend_handles_labels(),ncol=3,loc='outside lower center')
fig.suptitle('Offscreen window    /    7200 × 2000 Finish Cut stops at memory refusal')
fig.savefig(root/'actions.png',dpi=150)
