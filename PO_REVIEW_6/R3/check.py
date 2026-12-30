"""Offline integrity and regression checks on stored results."""
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
def db(a):return 10*np.log10(4*np.pi*abs(a)**2)
def near(a,b):np.testing.assert_allclose(np.ravel(a),np.ravel(b),rtol=0,atol=1e-8)
def get(name):return pd.read_csv(HERE/(name+'.csv'))
c=get('corners')
assert len(c)==2016
for (case,n,flip,part),x in c.groupby(['case','triangles','flip','component']):
    assert len(x)==168
    if part=='double':
        ref=db(np.load(HERE/f'control_{case}.npz')['double'])
        near(x.ref_dBsm,ref[1])
        near(x.range_dB,np.ptp(ref,axis=0))
    else:
        assert x.screened.sum()==145
    for method in ('old','bevel','native'):
        with np.load(HERE/f'{method}_{case}_{n}_{flip}.npz') as z:
            near(db(z['double' if part=='double' else 'amp']),x[method+'_dBsm'])
            near(x[method+'_dBsm']-x.ref_dBsm,x[method+'_dB'])
    assert abs(x.bevel_dB-x.native_dB).max()<1e-6
q=c[(c.component=='total')&c.screened&(c.triangles==44)&(c.flip==0)]
assert ((abs(q.old_dB)>3).sum(),(abs(q.native_dB)>3).sum())==(3,6)
q=c[(c.case=='wide')&(c.flip==0)]
assert abs(q.old_dB).max()>2.67 and abs(q.native_dB).max()<.10
w=get('rocket')
assert len(w)==3072
for (revision,case),x in w.groupby(['revision','case']):
    with np.load(HERE/f'{revision}_{case}.npz') as z:
        near(x.ref_dBsm,db(z['alone']))
        for label in ('amp','reverse'):
            near(x[label+'_dB'],db(z[label])-db(z['alone']))
            if revision!='bevel':assert abs(x[label+'_dB']).max()<1e-6
assert (abs(w[w.revision=='bevel'].amp_dB)>1.e-6).sum()==412
p=get('phase_rocket')
assert len(p)==768
for case,x in p.groupby('case'):
    ref=np.load(HERE/f'split_{case}.npz')['amp']
    near(x.ref_dBsm,db(ref))
    for rev in ('native','fallback'):
        a=np.load(HERE/f'{rev}_{case}.npz')['amp']
        near(x[rev+'_dB'],db(a)-db(ref))
        assert abs(a-ref).max()<1.e-10
phase=get('phase')
assert len(phase)==1536 and phase.C_abs.max()<7e-11 and phase.delta_abs.max()<1e-11
for name in ['C','numpy']:
    near(phase[name+'_abs'],np.hypot(phase[name+'_re']-phase.ref_re,phase[name+'_im']-phase.ref_im))
assert len(get('blocks'))==28 and get('blocks').max_abs.max()<1e-12
print('Checked three revisions over the prior base, all 2,016 corner rows, 3,072 rocket rows and 1,536 phase controls.')
