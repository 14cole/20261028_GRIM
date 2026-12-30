"""Exact geometry invariants and repeatability, with no physical accuracy label."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
def summary():
    geom=pd.read_csv(HERE/'geometry.csv')
    assert len(geom)==396 and geom.max_mm.notna().all()
    geom['over_1']=geom.error_pct.abs()>1
    g=geom.groupby(['group','trial']).agg(bodies=('case','size'),over_1pct=('over_1','sum'),
        min_pct=('error_pct','min'),max_pct=('error_pct','max'),missing=('missing','sum'),
        tested=('n','sum'),edges=('all_raw','sum'),edge_s=('edge_s','sum'),search_s=('search_s','sum'))
    g.to_csv(HERE/'geometry_summary.csv')
    print(g.to_string())
    sub=pd.read_csv(HERE/'subdivision.csv')
    assert len(sub)==160
    print(sub.groupby(['subdivided','trial']).agg(n=('n','sum'),missing=('missing','sum'),
        raw=('all_raw','sum'),edge_s=('shape_s','sum'),field_s=('field_s','sum'),rss=('peak_MiB','max')).to_string())

def check(i):
    cut=i<1200
    key=('cuts_' if cut else 'split_')+str(i)
    z=np.load(HERE/(key+'.npz'))
    az,el=z['az'],z['el']
    a=10*np.log10(4*np.pi*abs(z['amp'])**2)
    assert a.shape==(4,len(az),len(el),2) and np.isfinite(a).all()
    ix=pd.MultiIndex.from_product([az,el,['VV','HH']],names=['az_deg','el_deg','pol'])
    df=ix.to_frame(index=False).assign(case=i,GHz=1 if cut else 3)
    if cut:
        for j,(r,t,mem) in enumerate(z['metadata']):
            cost.append(dict(case=i,trial=j//2,shift_deg=j%2*15,max_mm=r,wall_s=t,peak_MiB=mem))
    for label,j in [('stock',0),('trial',2)]:
        df[label]=a[j].ravel()
        df[label+'_alt']=a[j+1].ravel()
        df[label+'_diff']=(a[j+1]-a[j]).ravel()
        df[label+'_depth']=(a[j].max(axis=0)-a[j]).ravel()
        df[label+'_miss']=df[label+'_diff'].abs()>3
    df['drift']=df.trial-df.stock
    df['drift_miss']=df.drift.abs()>3
    df['gain']=df.stock_miss&~df.trial_miss
    df['loss']=~df.stock_miss&df.trial_miss
    df['depth_from_dB']=(df.stock_depth//10).astype(int)*10
    fig,axes=plt.subplots(2*len(el),2,figsize=(12,4.7*len(el)),layout='constrained',sharex=True)
    for l,p in np.ndindex(len(el),2):
        top,bot=axes[2*l:2*l+2,p]
        top.set_title(f"Case {i} · {1 if cut else 3} GHz · {int(el[l])}° elevation · {['VV','HH'][p]}")
        for j,name,col in [(0,'Stock','#b54c2a'),(2,'Trial','#04637a')]:
            y=a[j:j+2,:,l,p]
            top.plot(az,y[0],color=col,label=name)
            top.plot(az,y[1],color=col,ls='--',label=name+(' +15° search' if cut else ' subdivided'))
            bot.plot(az,y[1]-y[0],color=col,label=name+' change')
        bot.plot(az,(a[2]-a[0])[:,l,p],color='#746991',lw=.95,ls=':',label='Trial − stock')
        bot.axhspan(-3,3,color='#deeae6',zorder=-1)
        if not p:
            top.set_ylabel('RCS (dBsm)')
            bot.set_ylabel('Difference (dB)')
        if l==len(el)-1:bot.set_xlabel('Azimuth (degrees)')
        for ax in (top,bot):
            ax.grid(alpha=.20)
            ax.set_xticks(range(0,361,60))
    axes[0,0].legend(ncol=2,fontsize=8)
    axes[1,0].legend(ncol=3,fontsize=8)
    fig.savefig(HERE/(key+'.png'),dpi=120)
    plt.close(fig)
    return df
if __name__=='__main__':
    summary()
    cost=[]
    d=pd.concat([check(i) for i in [52,372,1012,1200,1216]],ignore_index=True)
    pd.DataFrame(cost).to_csv(HERE/'cost.csv',index=False)
    d.to_csv(HERE/'levels.csv',index=False)
    d.groupby(['case','pol','depth_from_dB']).agg(n=('case','size'),stock=('stock_miss','sum'),
        trial=('trial_miss','sum'),drift=('drift_miss','sum'),gain=('gain','sum'),loss=('loss','sum')).to_csv(HERE/'depth.csv')
    print(d.groupby('case').agg(stock=('stock_miss','sum'),trial=('trial_miss','sum'),
        drift=('drift_miss','sum'),max_stock=('stock_diff',lambda x:x.abs().max()),
        max_trial=('trial_diff',lambda x:x.abs().max()),gain=('gain','sum'),loss=('loss','sum')).to_string())
    print(d.loc[d.groupby('case').stock_diff.apply(lambda x:x.abs().idxmax())].to_string(index=False))
