"""Offline scores. No GRIM imports."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
az=np.arange(0.,360.,5.)

def db(x):
    assert np.isfinite(x).all() and (abs(x)>0).all()
    return 10*np.log10(4*np.pi*abs(x)**2)


def rows(suite,x,base,stock,trial,trial_base):
    out=pd.DataFrame(dict(suite=suite,case=x.case,triangles=x.triangles,GHz=x.GHz,
                   el_deg=x.el_deg,az_deg=np.repeat(az,2),pol=np.tile(['VV','HH'],len(az)),
                   reference_dBsm=db(base).ravel(),depth_dB=(db(base).max(axis=0)-db(base)).ravel(),
                   stock_dBsm=db(stock).ravel(),trial_dBsm=db(trial).ravel(),
                   trial_alone_dBsm=db(trial_base).ravel(),
                   stock_error_m=abs(stock-base).ravel(),trial_error_m=abs(trial-base).ravel()))
    out['stock_dB']=out.stock_dBsm-out.reference_dBsm
    out['trial_dB']=out.trial_dBsm-out.reference_dBsm
    out['trial_pair_dB']=out.trial_dBsm-out.trial_alone_dBsm
    out['trial_alone_dB']=out.trial_alone_dBsm-out.reference_dBsm
    return out

def draw(frame,suite):
    d=frame[frame.suite==suite]
    groups=list(d.groupby('case',sort=False))
    n=len(groups)
    fig,axes=plt.subplots(2*n,2,figsize=(12,2.45*n+1.6),sharex=True,layout='constrained',
                          gridspec_kw=dict(height_ratios=[1.3,1.]*n))
    for i,(key,cut) in enumerate(groups):
        for j,pol in enumerate(['VV','HH']):
            top,low=axes[2*i:2*i+2,j]
            t=cut[cut.pol==pol]
            top.set_title(f'{key}   /   {t.GHz.iat[0]:g} GHz   /   {t.el_deg.iat[0]:g}° elevation   /   {pol}',fontsize=10)
            top.plot(az,t.reference_dBsm,c='#213950',lw=2.8,label='Separate lifts' if suite=='single' else 'Frequency alone')
            if max(abs(t.stock_dB))>2:
                low.axhspan(-3,3,color='#e6f2ec')
            for label,s,c,ls in [('Submitted','stock','#bd481d','--'),('Trial','trial','#127764',':')]:
                top.plot(az,t[s+'_dBsm'],c=c,lw=1.5,ls=ls,label=label)
                low.plot(az,t[s+'_dB'],c=c,lw=1.4,ls=ls)
            if not j:top.set_ylabel('dBsm');low.set_ylabel('Δ dB')
            if i==n-1:low.set_xlabel('Azimuth (degrees)')
            if t.stock_dB.abs().max()<.01:low.set_ylim(-.01,.01)
            for ax in [top,low]:
                ax.set_xlim(0,360)
                ax.set_xticks(range(0,361,60))
                ax.grid(alpha=.2)
                ax.spines[['top','right']].set_visible(False)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',frameon=False,ncol=3)
    fig.savefig(HERE/(suite+'.png'),dpi=112)
    plt.close(fig)

def score():
    tables=[]
    times=[]
    for name in ['stock','trial']:
        q=pd.read_csv(HERE/(name+'_timing.csv'))
        q['method']=name
        times.append(q)
    tt=pd.concat(times,ignore_index=True)
    tt.groupby(['suite','method']).agg(calls=('case','size'),cpu_s=('cpu_s','sum'),
                         wall_s=('wall_s','sum'),peak_MiB=('peak_MiB','max')).to_csv(HERE/'timing.csv')
    with np.load(HERE/'stock.npz') as st,np.load(HERE/'trial.npz') as tr,np.load(HERE/'separate.npz') as iso:
        for x in times[0].iloc[::2].itertuples():
            key=f'{x.suite}_{x.case}'
            a,b=st[key];c,d=tr[key]
            tables.append(rows(x.suite,x,a,b,d,c))
        for x in pd.read_csv(HERE/'isolation.csv').itertuples():
            if x.GHz==5:
                a,b,c=iso[f'{x.case}_5'][:3]
                tables.append(rows('single',x,a,b,c,c))
    df=pd.concat(tables,ignore_index=True)
    df['depth_from_dB']=(df.depth_dB//10)*10
    for name in ['stock','trial']:
        df[name+'_shift']=abs(df[name+'_dB'])>1e-6
        df[name+'_miss']=abs(df[name+'_dB'])>3
        df[name+'_abs']=abs(df[name+'_dB'])
    df['gained']=df.stock_miss&~df.trial_miss
    df['lost']=~df.stock_miss&df.trial_miss
    df.to_csv(HERE/'levels.csv',index=False)
    for filename,keys in [('totals',['suite']),('summary',['suite','case','pol']),('depth',['suite','depth_from_dB','pol'])]:
        z=df.groupby(keys).agg(n=('case','size'),stock_shift=('stock_shift','sum'),trial_shift=('trial_shift','sum'),
             stock_miss=('stock_miss','sum'),trial_miss=('trial_miss','sum'),gained=('gained','sum'),lost=('lost','sum'),
             max_stock_dB=('stock_abs','max'),max_trial_dB=('trial_abs','max'),max_trial_m=('trial_error_m','max'))
        z.to_csv(HERE/(filename+'.csv'))
        if filename=='totals':print(z.to_string())
    for key,part in df.groupby('suite'):
        print(key,part.loc[part.stock_abs.idxmax()].iloc[:12].to_dict())
        draw(df,key)

if __name__=='__main__':score()
