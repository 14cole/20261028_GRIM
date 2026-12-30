"""Paired VV and HH levels over azimuth. Differences use each method's own control."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
OUT=HERE/'plots'
OUT.mkdir(exist_ok=True)
def compare(prefix,case,groups,pairs=(('stock','Submitted'),('trial','Trial'))):
    n=len(groups)
    fig,axes=plt.subplots(4,n,figsize=(4.9*n,8.9),sharex='col',squeeze=False,layout='constrained',
                           gridspec_kw={'height_ratios':[1.5,1.,1.5,1.]})
    for j,(title,d) in enumerate(groups):
        axes[0,j].set_title(f'{case}   /   {title}',fontsize=11)
        micro=prefix=='metal'
        for k,p in enumerate(['VV','HH']):
            hi,lo=axes[2*k:2*k+2,j]
            a=d[d.pol==p].sort_values('az_deg')
            x=a.az_deg
            if not micro:lo.axhspan(-3,3,color='#e5f3ed')
            lo.axhline(0,color='#8299ae',lw=.6)
            for (key,label),col in zip(pairs,['#a4491d','#114d82','#216341']):
                hi.plot(x,a[key+'_ref_dBsm'],color=col,lw=1.45,label=label+' control')
                hi.plot(x,a[key+'_dBsm'],color=col,lw=1.2,ls='--',marker='.',ms=3,label=label+' test')
                lo.plot(x,a[key+'_dB'],color=col,lw=1.35,marker='.',ms=3)
            for ax in [hi,lo]:
                ax.grid(alpha=.23)
                ax.spines[['top','right']].set_visible(False)
                ax.set_xticks(np.arange(0,361,60))
                ax.tick_params(labelsize=8)
            if j==0:
                hi.set_ylabel(p+'   dBsm')
                lo.set_ylabel('Test − control (dB)')
            if k:lo.set_xlabel('Control azimuth (degrees)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=3 if len(pairs)==3 else 4,frameon=False,fontsize=10)
    fig.savefig(OUT/f'{prefix}_{case}.png',dpi=115)
    plt.close(fig)
def all_plots(df):
    for i,d in df[df.test.isin(['turn','cycle','mirror'])].groupby('case'):
        f=d.loc[d.stock_dB.abs().idxmax(),'GHz']
        compare('pose',i,[(f'{event.title()}   /   {f:g} GHz',d[(d.test==event)&(d.GHz==f)])
                         for event in ['turn','mirror','cycle']])
    for k in ['metal','tip']:
        for i,d in df[df.test==k].groupby('case'):
            compare(k,i,[(f'{f:g} GHz',a) for f,a in d.groupby('GHz')])
    x=df[df.test=='flip']
    for name,keys in [('pair1',['d-1','d1200']),('pair2',['d1216','d1232'])]:
        compare('flip',name,[(i+'   /   10 GHz',x[x.case==i]) for i in keys])
def cross_plots(d):
    for i,x in d.groupby('case'):
        compare('cross',i,[(k.title()+'   /   10 GHz',x[x.test==k]) for k in ['flip','turn','shuffle']],
              (('stock','Submitted'),('pose','Pose'),('planar','Planar')))
