"""Round 6 R2 numerical checks on archived arrays, without GRIM or network access."""
from pathlib import Path
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent

def equal(a,b):
    np.testing.assert_allclose(np.ravel(a),np.ravel(b),atol=1.e-8,rtol=0)

def db(a):
    assert np.isfinite(a).all() and (abs(a)>0).all()
    return 10*np.log10(4*np.pi*abs(a)**2)

def table(name):return pd.read_csv(HERE/(name+'.csv'))


q=table('contacts')
for group,n,pos,expected in [('prior',17,10,(9,2,0)),('random',384,212,(187,95,0))]:
    for method,miss in zip(['base','ray','ribbon'],expected):
        y=q[(q.group==group)&(q.method==method)]
        assert len(y)==n and y.expected.sum()==pos
        assert ((~y.actual)&y.expected).sum()==miss
        assert not (y.actual&~y.expected).any()
        assert (y.actual==y.grouped_hit).all()
        if method=='ribbon':
            z=y[y.expected]
            equal(z.found_mm,z.nearest_mm)
            equal(z.actual_gap_mm,z.expected_gap_mm)

g=table('gaps')
a=g[g.method=='ribbon']
equal(a.expected_mm,a.found_mm)
assert len(a)==9
for mode,mm in [('base',130.),('ray',58.081616522),('ribbon',0.)]:
    z=g[(g.method==mode)&(g.kind=='stacked')&(g.gap_mm==.085)]
    assert len(z)==1 and abs(z.rim_mm.iat[0]-mm)<1e-5

x=table('levels')
cost=table('cost')
assert len(x)==3168 and len(cost)==110
for mode in ('base','ray','ribbon','union','union_flip'):
    with np.load(HERE/f'{mode}.npz') as a:
        for (case,bounce),v in x.groupby(['case','bounce']):
            key=case+'_'+bounce+'_'
            lev=db(a[key+'amp'])
            equal(v[mode+'_dBsm'],lev)
            equal(v[mode+'_batch_dBsm'],db(a[key+'batch']))
            if mode!='union':equal(v[mode+'_dB'],v[mode+'_dBsm']-v.union_dBsm)
            if mode=='union':equal(v.depth_dB,lev.max(axis=0)-lev)
            assert abs(v[mode+'_repeat_dB']).max()<1.e-6
equal(x.ray_dBsm,x.ribbon_dBsm)
a=cost.pivot(index=['case','bounce'],columns='method',values='rim_mm')
equal(a.ribbon,a.union)
assert (abs(a.base-a.union)>1.e-6).sum()==18
y=table('whole_levels')
assert len(y)==576
for case,n,kept in [('F',1,143),('G',2,63)]:
    signals=[]
    for j in range(n+1):
        with np.load(HERE/f'whole_{case}_{j}.npz') as a:signals.extend(db(a['amp'][:,:,0,:2]))
    for bounce in ('one','auto'):
        b=y[(y.case==case)&(y.bounce==bounce)]
        equal(b.whole_dBsm,signals[-2])
        equal(b.range_dB,np.ptp(signals[-4:],axis=0))
        equal(b.range_all_dB,np.ptp(signals,axis=0))
        equal(b.depth_dB,signals[-2].max(axis=0)-signals[-2])
        assert b.screened.sum()==kept
        for mode in ['base','union','ribbon']:
            equal(b[mode+'_dB'],b[mode+'_dBsm']-b.whole_dBsm)
for prefix,data in [('',x),('whole_',y)]:
    for r in table(prefix+'totals').itertuples():
        part=data[data.bounce==r.bounce]
        if r.scope=='screened':part=part[part.screened]
        before=abs(part.base_dB)>3
        after=abs(part[r.method+'_dB'])>3
        assert (len(part),after.sum(),(before&~after).sum(),(~before&after).sum())==(r.n,r.over3,r.gain,r.loss)
print('Checked 401 contact queries per method, 3,168 comparisons to one solid and 576 against full wave.')
for prefix,original,corrected in [('',143,2),('whole_',332,339)]:
    counts=table(prefix+'levels')
    assert (abs(counts.base_dB)>3).sum()==original
    assert (abs(counts.ribbon_dB)>3).sum()==corrected
both=table('boundary')
for method in ['ray','ribbon']:
    t=both[both.method==method]
    assert len(t)==36 and t[t.offset_um<0].retained.all() and not t[t.offset_um>0].retained.any()
for method in ['base','ribbon']:
    tests=table(method+'_tests')
    assert len(tests)==8 and tests.ran.sum()==8
    assert not tests.failure_count.any() and not tests.errors.any()
print('The submitted assembly joint regressions passed on both tested paths.')
z=table('bor_tests')
assert len(z)==2 and z.ran.sum()==2 and not z.failure_count.any() and not z.errors.any()
print('The separate submitted round-body benchmark passed on both paths.')
