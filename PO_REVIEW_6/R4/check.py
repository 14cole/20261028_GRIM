"""Offline review of saved evidence. No solver imports, compilation or downloads."""
from pathlib import Path
import pandas as pd
import json
from constants import *
HERE=Path(__file__).resolve().parent
def close(a,b):
    np.testing.assert_allclose(np.ravel(a),np.ravel(b),rtol=0,atol=1.e-8)
def db(z):return 10*np.log10(4*np.pi*abs(z)**2)

p=pd.read_csv(HERE/'shapes.csv').set_index('case').sort_index()
assert len(p)==1000 and p.index.is_unique and (p.index==np.arange(1000)).all()
assert p.exception.isna().all() and (p.solids==p.parts).all() and not p.open_parts.sum()
assert p.prior_radius.sum()==31 and p.outline_checked.sum()==185 and p.block1.sum()==p.block2.sum()==80
for k in ('block1','block2'):
    assert len(p[p[k]==1].groupby(['family','nose','irregular',p.solids>1]))==80
assert p[p.outline_checked==0].found.isna().all()
a=pd.read_csv(HERE/'outlines.csv')
assert len(a)==185 and a.before_over1.sum()==31
close(a.now_mm,1000*a.radius_m*(1+a.radius_error_pct/100))
assert (a.found==1).all() and a.radius_error_pct.abs().max()<1.
assert p.tips.sum()==8688 and p.missed_tip.sum()==3 and not p.unexpected_smooth.sum()
assert set(p[p.missed_tip==1].index)=={39,787,851}
s=json.loads((HERE/'strict/observations.json').read_text())
assert len(s['status'])==15
assert {k for k,v in s['status'].items() if v!='PASS'}=={
    'Geometry.test_edge','Metal.test_mixed','Transfer.test_transfer',
    'Transform.test_diagonals','Transform.test_turn','Transform.test_mirror'}
r=pd.read_csv(HERE/'strict/levels.csv')
close(r.test_dBsm-r.base_dBsm,r.difference_dB)
assert len(r)==238 and sum(r.difference_dB.abs()>3)==5
d=pd.read_csv(HERE/'levels.csv')
assert (d.miss==(d.delta_dB.abs()>3)).all()
close(d.delta_dB,d.trial_dBsm-d.ref_dBsm)
st=dict(np.load(HERE/'stock.npz'))
for mode,group in d.groupby('method'):
    data=dict(np.load(HERE/(('stock' if mode=='one' else mode)+'.npz')))
    for (i,test),g in group.groupby(['case','test']):
        k=f'{i}_'
        part='_one' if mode=='one' else ''
        base=data[k+'base'+part]
        high=db(base).max(axis=0)
        if test in ('turn','mirror'):trial=data[k+test+part]
        elif test=='scale':trial=data[k+'scale']/2
        elif test=='duality':
            trial,base=data[k+'inv'][:,:,::-1],data[k+'z']
            high=db(base).max(axis=0)
        elif test=='angle':trial,base=base[1:2],base[:1]
        elif test=='frequency':
            trial,base=base[:,2:3],base[:,1:2]
            high=high[1:2]
        elif test=='base_shift':
            trial,base=base,st[k+'base']
            high=db(base).max(axis=0)
        else:raise AssertionError(test)
        close(g.ref_dBsm,db(base))
        close(g.trial_dBsm,db(trial))
        close(g.depth_dB,high-db(base))
q=d[(d.method=='stock')&d.test.isin(['turn','mirror','scale','duality'])]
assert len(q)==4*15*56 and len(q[q.original])==4*10*56
old=pd.read_csv(HERE/'prior.csv')
assert len(old)==2460
move=pd.read_csv(HERE/'paired.csv')
assert (move.gained==(move.miss_stock&~move.miss)).all()
assert (move.lost==(move.miss&~move.miss_stock)).all()
for name,group in move.groupby('method'):
    assert len(group)==(1680 if name=='one' else 336 if name=='validation' else 448)
assert q.groupby('test').miss.sum().to_dict()==dict(scale=0,duality=0,turn=41,mirror=12)
totals=pd.read_csv(HERE/'totals.csv')
for z in totals.itertuples():
    g=d[(d.method==z.method)&(d.test==z.test)]
    assert len(g)==z.n and g.miss.sum()==z.over3
    close(g.delta_dB.abs().max(),z.max_abs_dB)
    close(g.delta_dB.abs().median(),z.median_abs_dB)
parts=pd.read_csv(HERE/'residual.csv')
with np.load(HERE/'residual.npz') as residual:
    for i,mode in ((1043,'quartered'),(1057,'validation')):
        x=residual[str(i)]
        assert x.shape==(2,4,7,4,2)
        np.testing.assert_allclose(x[:,1:].sum(axis=1),x[:,0],rtol=0,atol=1e-12)
        with np.load(HERE/(mode+'.npz')) as raw:
            for n,tag in enumerate(('base','mirror')):
                np.testing.assert_allclose(x[n,0],raw[f'{i}_{tag}'],rtol=0,atol=1e-12)
        g=parts[parts.case==i]
        close(g.ref_dBsm,db(x[0,0]))
        close(g.mirror_dBsm,db(x[1,0]))
        close(g.diff_dB,g.mirror_dBsm-g.ref_dBsm)
        close(g.depth_dB,db(x[0,0]).max(axis=0)-db(x[0,0]))
        for j,name in enumerate(('total','surface','edge','later')):
            np.testing.assert_allclose(g[name+'_shift_m'],abs(x[1,j]-x[0,j]).ravel(),rtol=0,atol=1e-15)
        assert abs(x[1,1:3]-x[0,1:3]).max()<5e-14
print('R4 verified 1,000 meshes, 185 outline probes, 15 strict tests and',len(d),'field comparisons.')
