"""Offline numerical audit from archived complex fields, NumPy and pandas only."""
from pathlib import Path
import numpy as np
import pandas as pd

folder=Path(__file__).resolve().parent
source=folder.parents[2]/'PO_REVIEW_6/R5'
levels=pd.read_csv(folder/'levels.csv')
counts=pd.read_csv(folder/'sensitivity.csv')
names=['connected','root_zero','no_direct','no_mutual','uncoupled']

def db(a):return 10*np.log10(4*np.pi*np.abs(a)**2)
def same(x,y):np.testing.assert_allclose(x,y,rtol=1.e-10,atol=1.e-9)

for f in (3,5):
    d=levels[levels.GHz==f]
    assert len(d)==432
    az,el,pol=np.meshgrid(np.arange(0,360,5),[-60,0,60],['VV','HH'],indexing='ij')
    for key,arr in [('az_deg',az),('el_deg',el),('pol',pol)]:
        np.testing.assert_array_equal(d[key],arr.ravel())
    refs=[]
    for n,suffix in [(4,''),(3,''),(3,'_flip')]:
        with np.load(source/f'ref_offset_{n}_{f}{suffix}.npz') as q:refs.extend(db(q['amp']))
    refs=np.asarray(refs)
    assert refs.shape==(6,72,3,2)
    same(d.ref_dBsm,refs[0].ravel())
    same(d.range_dB,np.ptp(refs,axis=0).ravel())
    same(d.depth_dB,(refs[0].max(axis=0)-refs[0]).ravel())
    np.testing.assert_array_equal(d.screened,d.range_dB<=.5)
    z={}
    for n in (3,4):
        with np.load(folder/f'wings_{n}_{f}.npz') as q:
            assert q['error']<1.e-9 and q['constraint']<1.e-10
            assert q['wing1']+q['wing2']+q['wall']==q['rows']
            assert q['root_count']=={3:40,4:56}[n]
            with np.load(source/f'band_offset_{n}_{f}_1_32_1_control.npz') as b:
                same(q['connected'],b['amp'][-1])
                same(q['root_zero'],b['root_zero'])
            z[n]={k:db(q[k]).ravel() for k in names}
    stable={k:abs(z[4][k]-z[3][k])<=.5 for k in names}
    np.testing.assert_array_equal(d.common,d.screened & np.all(list(stable.values()),axis=0))
    for name in names:
        v=z[4][name]; a=z[3][name]
        same(d[name+'_dBsm'],v)
        same(d[name+'_grid3_dBsm'],a)
        same(d[name+'_movement_dB'],v-a)
        same(d[name+'_change_dB'],v-z[4]['connected'])
        same(d[name+'_dB'],v-d.ref_dBsm)
        errors=abs(v-refs.reshape(6,-1))
        same(d[name+'_best_dB'],errors.min(axis=0))
        same(d[name+'_worst_dB'],errors.max(axis=0))
        base=abs(z[4]['connected']-d.ref_dBsm)>3
        bad=errors[0]>3
        rows=counts[(counts.GHz==f)&(counts.method==name)].set_index('scope')
        for key,mask in [('all',np.ones(len(d),bool)),('screened',d.screened),('common',d.common),
                         ('paired',d.screened & stable[name] & stable['connected'])]:
            x=rows.loc[key]
            assert x.n==mask.sum()
            assert x.nominal_over3==(mask&bad).sum()
            assert x.all_six_over3==(mask&(errors.min(axis=0)>3)).sum()
            assert x.connected_over3==(mask&base).sum()
            assert x.gained==(mask&base&~bad).sum()
            assert x.lost==(mask&~base&bad).sum()
            assert x.move_over_half==(mask&~stable[name]).sum()
            assert x.change_over3==(mask&(abs(v-z[4]['connected'])>3)).sum()
print('Wings verified 864 samples, six whole-body reference fields and five variants on both band meshes.')
for x in pd.read_csv(folder/'overlap.csv').itertuples():
    d=levels[levels.GHz==x.GHz]
    sel=d.screened.copy()
    if x.scope=='all':sel[:]=True
    if x.scope=='common':sel=d.common
    if x.scope=='mutual_pair':
        for name in ('connected','no_direct','no_mutual'):sel&=d[name+'_movement_dB'].abs()<=.5
    direct=d.no_direct_dB.abs()>3
    both=d.no_mutual_dB.abs()>3
    assert x.n==sel.sum()
    assert x.direct_only==(sel&direct&~both).sum()
    assert x.both_only==(sel&~direct&both).sum()
    assert x.overlap==(sel&direct&both).sum()
    assert x.direct_robust==(sel&(d.no_direct_best_dB>3)&(d.no_mutual_worst_dB<=3)).sum()
    assert x.both_robust==(sel&(d.no_mutual_best_dB>3)&(d.no_direct_worst_dB<=3)).sum()
