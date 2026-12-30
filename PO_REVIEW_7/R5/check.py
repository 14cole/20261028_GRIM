"""Read back independent coupled fields, tab returns, sensitivities and eligible cuts."""
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'PO_REVIEW_6/R7'
read=lambda name:pd.read_csv(HERE/(name+'.csv'),float_precision='round_trip')
def eq(x,y):
    np.testing.assert_allclose(np.ravel(x),np.ravel(y),rtol=0,atol=2e-10)
def db(z):return 10*np.log10(4*np.pi*abs(z)**2)
d=read('levels')
timing=read('timing')
assert len(timing)==22 and len(d)==1296 and len(list(HERE.glob('fields*.npz')))==19
assert not d.duplicated(['GHz','az_deg','el_deg','pol']).any()
for j,f in enumerate([3,5,10]):
    q=d[d.GHz==f]
    M={3:24,5:24,10:40}[f]
    names=[]
    for a in timing[timing.GHz==f].itertuples():
        path=OLD/f'full_4_{f}_{M}_double.npz' if a.grid=='g4p8' else HERE/f"fields_{a.n}_{f}_{a.p}_{a.grid[-4:] if a.grid.endswith(('quad','flip')) else 'std'}.npz"
        with np.load(path) as z:
            eq(z['seams'],[.2159,.0381])
            eq(z['mode'][-2:],[M-8,M])
            assert z['residual'].max()<1e-9 and z['sym'].max()<1e-9
            if a.grid!='g4p8':assert z['audit'][:,-1].max()<1e-9
            assert np.isfinite(z['root']).all()
            eq([z['triangles'],z['rows'],z['meridian']],[a.triangles,a.rows,a.meridian])
            x=db(z['amp'][-1])
            eq(x,np.roll(x,18,axis=0))
            eq(q[a.grid+'_dBsm'],x)
            eq(q[a.grid+'_dB'],x.ravel()-q.ref_dBsm)
            names.append(a.grid)
            if a.grid=='g5p12':
                eq(q.lower_dBsm,db(z['amp'][-2]))
                eq(q.ref_dBsm,x)
                eq(q.depth_dB,x.max(axis=0)-x)
                names.append('lower')
    r=np.stack([q[k+'_dBsm'] for k in names])
    eq(q.extended_dB,np.ptp(r,axis=0))
    if f==10:r=np.delete(r,names.index('g4p8'),axis=0)
    assert len(r)==8
    eq(q.range_dB,np.ptp(r,axis=0))
    eq(q.screened,q.range_dB<=.5)
    eq(q.extended,q.extended_dB<=.5)
    for name in ['PO','option']:
        file=name.lower()+'_3.npz'
        with np.load(HERE/file) as z,np.load(OLD/file) as o:
            assert int(z['triangles'])==14752
            y=db(z['amp'][:,:,j]).ravel()
            eq(y,q[name+'_dBsm'])
            eq(y-q.ref_dBsm,q[name+'_dB'])
            eq(y-db(o['amp'][:,:,j]).ravel(),q[name+'_revision_dB'])
            eq(abs(y-r).min(0),q[name+'_best_dB'])
            eq(abs(y-r).max(0),q[name+'_worst_dB'])
for a in read('sensitivity').itertuples():
    v=d[d.GHz==a.GHz]
    if a.sector!='all':v=v[(v.el_deg==0)==(a.sector=='broadside')]
    x=(v[a.first+'_dBsm']-v[a.second+'_dBsm']).abs()
    eq([len(x),(x<=.5).sum(),(x>3).sum(),x.max(),x.median()],
       [a.n,a.within_half,a.over3,a.max_abs_dB,a.median_abs_dB])
common=d.groupby(['az_deg','el_deg','pol']).screened.transform('all')
both=d[d.GHz<10].groupby(['az_deg','el_deg','pol']).screened.transform('all').reindex(d.index,fill_value=False)
for a in read('cuts').itertuples():
    v=d[(d.GHz==a.GHz)&dict(all=True,common=common,common35=both,screened=d.screened,extended=d.extended)[a.scope]]
    for k in ['el_deg','pol','depth_from_dB','broadside']:
        if pd.notna(getattr(a,k)):
            field=(v.el_deg==0) if k=='broadside' else v[k]
            v=v[field==getattr(a,k)]
    x=v[a.method+'_dB'].abs()
    b=v.PO_dB.abs()
    eq([len(v),(x>3).sum(),x.max(),x.median(),((x<=3)&(b>3)).sum(),((x>3)&(b<=3)).sum()],
       [a.n,a.over3,a.max_abs_dB,a.median_abs_dB,a.gained,a.lost])
print('R5 checked 22 full-size grids, 1,296 levels per tab setting, eligibility and all cut counts.')
