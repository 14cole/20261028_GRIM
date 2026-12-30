"""Score the frozen outline filter on complete, uncut PEC references."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
def db(a):return 10*np.log10(4*np.pi*abs(a)**2+1e-100)
def evaluate(i):
    stock=np.load(HERE.parent/f'cuts_{i}.npz')
    az,el=stock['az'],stock['el']
    cuts=[50,37] if i==1012 else [65,50]
    cols=[]
    for mm in cuts:
        for eq in ['efie','cfie']:
            with np.load(HERE/f'{i}_{mm}_{eq}.npz') as z:
                assert np.array_equal(z['az'],az) and np.array_equal(z['el'],el)
                cols.append(db(z['amp'][...,:2]))
                costs.append(dict(case=i,max_edge_mm=mm,eq=eq,faces=int(z['triangles']),
                    unknowns=int(z['unknowns']),median_mm=z['edge_mm'][0],max_mm=z['edge_mm'][2],
                    rcond=min(z['rcond']),wall_s=float(z['solve_s']),peak_MiB=float(z['peak_MiB'])))
    ref=cols[2]
    xi=pd.MultiIndex.from_product([az,el,['VV','HH']],names=['az_deg','el_deg','pol'])
    d=xi.to_frame(index=False)
    d['case']=i
    d['GHz']=1.
    for a,key in zip(cols,['EFIE_coarse','CFIE_coarse','EFIE','CFIE']):d[key]=a.ravel()
    d['spread']=np.ptp(cols,axis=0).ravel()
    d['screen']=d.spread<=.5
    d['depth']=(ref.max(axis=0)-ref).ravel()
    d['depth_from_dB']=(d.depth//10).astype(int)*10
    plain=np.load(HERE/f'plain_{i}.npz')
    v=np.concatenate([db(stock['amp'][[0,2]]),db(plain['amp'])[None]])
    print(i,'plain PO wall seconds / MiB',float(plain['elapsed_s']),float(plain['peak_MiB']))
    for j,method in enumerate(['stock','trial','po']):
        d[method]=v[j].ravel()
        d[method+'_delta']=d[method]-d.EFIE
        d[method+'_miss']=abs(d[method+'_delta'])>3
        d[method+'_inside_all']=(abs(v[j]-cols).max(axis=0)<=3).ravel()
        d[method+'_outside_all']=((v[j]>np.max(cols,axis=0)+3)|(v[j]<np.min(cols,axis=0)-3)).ravel()
    d['gain']=d.stock_miss&~d.trial_miss
    d['loss']=~d.stock_miss&d.trial_miss
    d['gain_all']=d.stock_outside_all&d.trial_inside_all
    d['loss_all']=d.stock_inside_all&d.trial_outside_all
    d['worse']=abs(d.trial_delta)>abs(d.stock_delta)
    fig,axes=plt.subplots(4,2,sharex=True,layout='constrained',figsize=(13,10))
    for l,p in np.ndindex(2,2):
        top,bot=axes[2*l:2*l+2,p]
        top.set_title(f"Case {i} · 1 GHz · {int(el[l])}° elevation · {['VV','HH'][p]}")
        k=slice(None),l,p
        mask=np.ptp(cols,axis=0)[k]<=.5
        top.plot(az,ref[k],color='#232e43',lw=1.8,label='Fine EFIE')
        top.plot(az,cols[3][k],color='#7b8999',lw=1.1,ls='--',label='Fine CFIE')
        for a,name,col in [(v[2],'Plain PO','#8a698f'),(v[0],'GHOST stock','#bb4f2a'),(v[1],'GHOST trial','#007969')]:
            top.plot(az,a[k],lw=1.3,label=name,color=col)
            change=a[k]-ref[k]
            bot.plot(az,change,color=col,lw=1.25)
            bot.scatter(az[mask],change[mask],color=col,s=25,zorder=4)
        bot.axhspan(-3,3,color='#dbe9eb',zorder=-1)
        for ax in (top,bot):
            ax.grid(alpha=.20)
            ax.set_xticks(range(0,361,60))
        if not p:
            top.set_ylabel('RCS (dBsm)')
            bot.set_ylabel('Difference from EFIE (dB)')
        if l:bot.set_xlabel('Azimuth (degrees)')
    axes[0,0].legend(ncol=2,fontsize=8)
    fig.savefig(HERE/f'comparison_{i}.png',dpi=120)
    plt.close(fig)
    return d
def summarize(keys):
    return d.groupby(keys).agg(n=('case','size'),stock_miss=('stock_miss','sum'),
        trial_miss=('trial_miss','sum'),po_miss=('po_miss','sum'),gain=('gain','sum'),loss=('loss','sum'),
        gain_all=('gain_all','sum'),loss_all=('loss_all','sum'),worse=('worse','sum'))
costs=[]
d=pd.concat([evaluate(i) for i in [52,372,1012]],ignore_index=True)
d.to_csv(HERE/'levels.csv',index=False)
summarize(['case','screen','pol']).to_csv(HERE/'summary.csv')
summarize(['case','screen','pol','depth_from_dB']).to_csv(HERE/'depth.csv')
pd.DataFrame(costs).to_csv(HERE/'cost.csv',index=False)
print(summarize(['case','screen']).to_string())
print(summarize(['screen','depth_from_dB']).to_string())
for test in [d.gain_all,d.loss_all,d.gain,d.loss]:
    print(d[d.screen&test].nsmallest(1,'depth').to_string(index=False))
