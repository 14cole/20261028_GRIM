"""Compact comparison of each frequency. Run after score.py and audit.py."""
from score import root,cases,csv,np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator,NullLocator
from matplotlib.lines import Line2D
def rows(name):
    with (root/(name+'.csv')).open() as stream:return list(csv.DictReader(stream))
xy=[(t,f) for t,v in cases.items() for f in v[-1]]
idx={k:i for i,k in enumerate(xy)}
scores={(a['method'],a['pol'],a['worst_case'],float(a['GHz'])):abs(float(a['signed_error_db']))
    for a in rows('by_frequency') if a['depth_limit']=='all' and a['group']!='dense'}
times={(a['mode'],a['tag'],float(a['f'])):float(a['seconds']) for a in rows('timings') if float(a['step'])==5}
fig=plt.figure(figsize=(14,8.7),facecolor='white')
gs=fig.add_gridspec(3,1,left=.081,right=.981,top=.806,bottom=.146,hspace=.135,height_ratios=[1,1,.76])
axes=[fig.add_subplot(gs[i,0]) for i in range(3)]
ink='#152e45';muted='#40596c';orange='#b74721';blue='#1c6397';green='#008061'
fig.text(.065,.945,'A shared mesh needs enough detail at the opening',color=ink,fontsize=21,weight='bold')
fig.text(.065,.905,'Filled seam minus intact skin   /   37 monostatic looks per frequency   /   Absolute level error against independent spectral elements',color=muted,fontsize=12)
styles=[('automatic',orange,'o','Separate Automatic'),('shared',blue,'s','Same exterior only'),('graded',green,'D','Same exterior with finer lip panels and checks')]
fig.legend(handles=[Line2D([0],[0],marker=m,color=c,label=t,lw=1.6,ms=5) for _,c,m,t in styles],
           frameon=False,loc='center left',bbox_to_anchor=(.057,.863),ncol=3,labelcolor=ink,fontsize=11)
for n,ax in enumerate(axes):
    ax.set_xlim(-.5,len(xy)-.5)
    for i,(t,body) in enumerate(cases.items()):
        js=[idx[t,f] for f in body[-1]]
        if i%2==0:ax.axvspan(js[0]-.5,js[-1]+.5,color='#f1f5f8',zorder=0)
        if n==0:ax.text(np.mean(js),1.046,f'{t}   {body[3]:g} mm',ha='center',transform=ax.get_xaxis_transform(),color=ink,fontsize=10,weight='bold')
    ax.spines[:].set_visible(False);ax.set_axisbelow(True)
    ax.grid(axis='y',color='#dce5e9',linewidth=.8)
    ax.tick_params(length=0,pad=5,colors=muted,labelsize=9)
    ax.set_xticks([])
for ax,pol in zip(axes,['HH','VV']):
    ax.set_yscale('log')
    ax.set_ylim(2.e-5,90)
    ax.yaxis.set_major_locator(FixedLocator([.0001,.001,.01,.1,1,10]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_yticklabels(['0.0001','0.001','0.01','0.1','1','10'])
    ax.set_ylabel(pol+' worst error (dB)',color=ink,fontsize=11,labelpad=9)
    ax.axhline(3,ls=(0,(5,4)),c='#7a5063',lw=1.2)
    ax.text(32.9,4.7,'3 dB',color='#7a5063',ha='right',fontsize=9,weight='bold')
    for method,c,m,_ in styles:
        for t,v in cases.items():
            js=[idx[t,f] for f in v[-1]]
            vals=[scores.get((method,pol,t,f),np.nan) for f in v[-1]]
            ax.plot(js,vals,marker=m,color=c,lw=1.45,ms=4.8,markeredgecolor='white',markeredgewidth=.5,zorder=3)
ax=axes[2]
for mode,color,shift in [('base',orange,-.192),('graded',green,.192)]:
    ax.bar(np.arange(len(xy))+shift,[times[mode,t,f] for t,f in xy],width=.36,color=color)
ax.set_ylabel('Pair time (s)',color=ink,fontsize=11,labelpad=16)
ax.set_xticks(range(len(xy)),[f'{f:g}' for _,f in xy],rotation=62,ha='right')
ax.set_xlabel('Frequency (GHz) within each seam case',color=ink,fontsize=11,labelpad=6)
fig.text(.065,.04,'Widths appear above each group. Error axes use a log scale. Gaps in the blue series mark incompatible meshes at C 2.5 and F 9.5 GHz.',color=muted,fontsize=10)
fig.text(.065,.018,'Times include both solves, checks, retries and saved fields. One CPU thread. Samples are equally spaced on this chart. Reference disagreements reach 0.021 dB.',color=muted,fontsize=10)
fig.savefig(root/'sweep.png',dpi=145)
