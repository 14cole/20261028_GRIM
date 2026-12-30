"""Verify the measured raw amplitudes, trial controls and sampled ray paths offline."""
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
def equal(a,b):
    np.testing.assert_allclose(np.ravel(a),np.ravel(b),atol=1e-9,rtol=0)
def db(x):return 10*np.log10(4*np.pi*abs(x)**2)
levels=pd.read_csv(HERE/'levels.csv')
p=levels[levels.suite!='single']
assert len(p)==3312 and not p.duplicated(['suite','case','az_deg','pol']).any()
for k in ('stock','trial'):
    equal(levels[k+'_dBsm']-levels.reference_dBsm,levels[k+'_dB'])
    assert (levels[k+'_miss']==(levels[k+'_dB'].abs()>3)).all()
assert p.trial_dB.abs().max()<1e-6 and p.trial_alone_dB.abs().max()<1e-6
stats=p.groupby('suite')[['stock_shift','stock_miss']].sum()
assert stats.to_dict('index')=={k:dict(stock_shift=n,stock_miss=m) for k,n,m in
                                [('base',70,0),('selected',180,6),('rails',56,1),('auto',48,1)]}
assert not p[p.case=='lid_off'].stock_shift.any()
with np.load(HERE/'stock.npz') as s,np.load(HERE/'trial.npz') as t:
    for case in ('rail','D','E','F'):
        assert abs(np.diff(s['auto_'+case],axis=0)-np.diff(s['rails_'+case],axis=0)).max()<1.e-12
    for (suite,name),g in p.groupby(['suite','case']):
        key=f'{suite}_{name}'
        a,b=s[key]
        c,d=t[key]
        equal(g.reference_dBsm,db(a))
        equal(g.stock_dBsm,db(b))
        equal(g.trial_alone_dBsm,db(c))
        equal(g.trial_dBsm,db(d))
        equal(g.depth_dB,db(a).max(axis=0)-db(a))
        equal(g.trial_error_m,abs(d-a))
        assert abs(d-a).max()<1.e-11
old=pd.read_csv(HERE.parents[1]/'PO_REVIEW_5/R5/evidence/levels.csv')
prior=p[p.suite.isin(('base','selected'))]
keys=['suite','case','GHz','az_deg','el_deg','pol']
old=old.set_index(keys).loc[pd.MultiIndex.from_frame(prior[keys])]
equal(prior.reference_dBsm,old.standalone_dBsm)
equal(prior.stock_dBsm,old.submission_dBsm)
rays=pd.read_csv(HERE/'ray_paths.csv')
assert len(rays)==3*(2+22+18+189)
np.testing.assert_array_equal(rays.clear,np.tile([False,True,False],len(rays)//3))
assert (rays.clear==(rays.hit_triangle==-1)).all()
equal(rays.lift_mm,np.tile([0,3,5],len(rays)//3))
with np.load(HERE/'separate.npz') as data:
    for row in pd.read_csv(HERE/'isolation.csv').itertuples():
        key=f'{row.case}_{row.GHz:g}'
        ref,stock,trial,*pieces=data[key]
        weights=data[key+'_weights']
        ref2=(np.stack(pieces)*weights[:,None,None]).sum(axis=0)
        assert abs(ref2-ref).max()<1.e-12 and abs(trial-ref).max()<1.e-12
        if row.GHz==5.:
            g=levels[(levels.suite=='single')&(levels.case==row.case)]
            equal(g.reference_dBsm,db(ref))
            equal(g.stock_dBsm,db(stock))
            equal(g.trial_dBsm,db(trial))
        else:
            g=p[(p.case==row.case)&(p.suite.isin(('base','rails')))]
            equal(g.reference_dBsm,db(ref))
            equal(g.stock_dBsm,db(stock))
assert len(levels[levels.suite=='single'])==1152
assert levels[levels.suite=='single'].stock_shift.sum()==86
assert levels.trial_dB.abs().max()<1.e-6
print('R1 verified 3,312 list checks, 1,152 single-frequency samples and 231 affected ray triples.')
