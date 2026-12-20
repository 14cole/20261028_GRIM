"""Optional report figures. Use an existing Python runtime with Matplotlib."""
import csv,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
ink='#183043'; muted='#486070'; teal='#017970'; amber='#b85018'; blue='#3868b1'
plt.rcParams.update({'font.size':11,'text.color':ink,'axes.labelcolor':muted,'xtick.color':muted,'ytick.color':ink,'axes.edgecolor':'#d2dfe6',
    'font.family':'DejaVu Sans','axes.spines.left':False,'axes.spines.right':False,'axes.spines.top':False})
def make(title,sub,footer):
    fig,ax=plt.subplots(figsize=(8,5.3),dpi=170)
    fig.subplots_adjust(left=.26,bottom=.225,top=.77,right=.94)
    fig.text(.03,.91,title,weight='bold',fontsize=17)
    fig.text(.03,.844,sub,color=muted)
    fig.text(.03,.043,footer,color=muted,fontsize=10)
    ax.tick_params(length=0,pad=8);ax.set_axisbelow(True)
    return fig,ax
with open('timings.csv') as f:rows=list(csv.DictReader(f))
fig,ax=make('Time saved across six bistatic workloads','Four fresh-process pairs per case   /   Linux CPU   /   Complete solver call',
 'Dots show individual pairs. Diamonds compare the two medians. Left of zero means slower.')
ax.set_xlim(-6,36);ax.set_ylim(-.7,5.7);ax.grid(axis='x',color='#e1e9ee')
ax.axvline(0,color=muted,lw=1)
names=['Magnetic · 361','PEC · 3,601','P2 · 1,441','Dense · 2,161','PEC 4T · 3,601','Nested · 2,161']
ax.set_yticks(range(6),names[::-1]);ax.xaxis.set_major_formatter(FuncFormatter(lambda v,_:f'{v:g}%'))
for j,r in enumerate(rows):
    tag=r['tag'];mid=-float(r['time_pct'])
    def t(arm,i):
        with open(f'timing/{tag}-{arm}-{i}.json') as f:return json.load(f)['seconds']
    xs=[100*(1-t('spectral',i)/t('direct',i)) for i in range(1,5)]
    y=5-j;c=teal if j else amber
    ax.plot([min(xs),max(xs)],[y,y],color=c,alpha=.6,lw=2)
    ax.scatter(xs,[y]*4,c=c,alpha=.65,s=32)
    ax.scatter([mid],[y],marker='D',s=64,color=c,edgecolor='white',zorder=5)
    ax.text(max(xs)+1.1,y,f'{mid:.1f}%',ha='left',va='center',weight='bold',fontsize=10)
ax.set_xlabel('Reduction in elapsed time',labelpad=10);fig.savefig('timing.png')
fig,ax=make('A null can expose a small operator error','Displaced dielectric core   /   1.13 GHz   /   VV   /   2,944 unknowns',
 'Each marker is one requested angle. Errors use the dense peak for this incident direction.')
fig.subplots_adjust(left=.14,right=.97,top=.71)
with open('raw/grain-points.json') as f:z=json.load(f)['roots'][0]
a=np.load('raw/grain-dense.npz');row=np.where(a['inc']==z['inc'])[0][0]
b=a['fields'][row,:,0];p=abs(b).max()
strength=20*np.log10(abs(b)/p)
ax.axvspan(-200,-80,color='#eff4f8')
ax.axvline(-80,ls=':',color=muted);ax.text(-77,2e-9,'−80 dB',fontsize=10)
for m,l,c in [('standard','Standard fit',amber),('weighted','Weighted fit',blue),('synthesis','Projection only',teal)]:
    d=np.load('raw/grain-'+('weighted' if m=='synthesis' else m)+'.npz')
    v=d['fields'][row,:,0]
    err=abs(v-b if m!='synthesis' else d['spectral'][row,:,0]-v)/p
    ax.scatter(strength,err,c=c,s=13,label=l,alpha=.85)
ax.set_yscale('log');ax.set_ylim(1e-17,2e-8);ax.set_xlim(-200,-40)
ax.plot([-200,-80],[1.74532925e-11]*2,c=ink,ls='--',lw=1.35)
ax.text(-196,2.5e-12,'Proposed absolute limit',fontsize=10)
ax.set_ylabel('Absolute error / peak');ax.set_xlabel('Reference level relative to peak (dB)',labelpad=9)
ax.legend(ncol=3,frameon=False,loc='lower left',bbox_to_anchor=(-.10,1),fontsize=10)
fig.savefig('null.png')
