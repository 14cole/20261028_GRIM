"""Compare in-place packed solves with saved uncompressed external references."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
def db(a):
    return 10*np.log10(4*np.pi*abs(a)**2+1e-100)
def compare(key):
    z=np.load(HERE/f'{key}.npz')
    cf=key.startswith('cf_')
    if key=='old_3':
        ref=np.load(HERE.parents[2]/'PO_REVIEW_2/R4/48+35_3.npy')
    else:
        orig=np.load(HERE.parent/(key.removeprefix('cf_')+'_3.npz'))
        assert np.array_equal(z['az'],orig['az']) and np.array_equal(z['el'],orig['el'])
        ref=orig['amp'][int(cf),...,:2]
    packed=z['amp'][...,:2]
    r,s=db(ref),db(packed)
    depth=r.max(axis=0)-r
    ix=pd.MultiIndex.from_product([z['az'],z['el'],['VV','HH']],names=['az_deg','el_deg','pol'])
    d=ix.to_frame(index=False).assign(run=key,GHz=float(z['f']),triangles=int(z['triangles']),
        original_dBsm=r.ravel(),packed_dBsm=s.ravel(),delta_dB=(s-r).ravel(),depth_dB=depth.ravel(),
        field_change_m=abs(packed-ref).ravel(),workers=int(z['workers']),peak_MiB=float(z['peak_MiB']),
        wall_s=float(z['elapsed_s']))
    assert np.isfinite(s).all() and abs(s-r).max()<.001
    fig,axes=plt.subplots(4,2,figsize=(11,8),layout='constrained',sharex=True)
    for i,j in np.ndindex(2,2):
        a,b=axes[2*i:2*i+2,j]
        a.plot(z['az'],r[:,i,j],color='#20446c',lw=2.5,label='Original')
        a.plot(z['az'],s[:,i,j],color='#e4902c',lw=1.4,ls='--',label='Packed')
        b.plot(z['az'],1e6*(s-r)[:,i,j],color='#147568')
        a.set_title(f"{key} · {int(z['f'])} GHz · {int(z['el'][i])}° elevation · {['VV','HH'][j]}")
        for ax in [a,b]:
            ax.grid(alpha=.22)
            ax.set_xticks(range(0,361,60))
        if i:b.set_xlabel('Azimuth (degrees)')
        if not j:
            a.set_ylabel('RCS (dBsm)')
            b.set_ylabel('Difference (µdB)')
    axes[0,0].legend(ncol=2,fontsize=8)
    fig.savefig(HERE/f'check_{key}.png',dpi=115)
    plt.close(fig)
    return d

if __name__=='__main__':
    d=pd.concat([compare(k) for k in ['four_1','four_3','wing_1','wing_3','cf_four_1','old_3']])
    d['miss']=d.delta_dB.abs()>3
    d['depth_from_dB']=d.depth_dB.floordiv(10).astype(int)*10
    d.to_csv(HERE/'checks.csv',index=False)
    d.groupby(['run','pol','depth_from_dB']).agg(n=('miss','size'),over_3=('miss','sum'),
        min_delta=('delta_dB','min'),max_delta=('delta_dB','max')).to_csv(HERE/'check_depth.csv')
    print(d.iloc[d.delta_dB.abs().argmax()])
    print(d.groupby('depth_from_dB').miss.agg(['size','sum']))
    print(d.groupby('run').delta_dB.agg(['min','max']))
