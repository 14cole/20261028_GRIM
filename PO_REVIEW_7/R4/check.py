"""R4 archived complex fields and physical seam checks. No solver imports."""
from pathlib import Path
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'PO_REVIEW_6/R7'
d=pd.read_csv(HERE/'levels.csv',float_precision='round_trip')
assert len(d)==3456
def db(a):
    return 10*np.log10(4*np.pi*abs(a)**2)
def eq(x,y):
    np.testing.assert_allclose(np.ravel(x),np.ravel(y),atol=1.e-12,rtol=0)
for (n,f),rows in d.groupby(['n','GHz']):
    M=40 if f==10 else 24
    z=np.load(BASE/f'full_{n}_{f}_{M}.npz')
    old=z['amp'][-2:]
    ref=db(old)
    eq(rows.ref_dBsm,ref)
    eq(rows.depth_dB,ref.max(axis=1,keepdims=True)-ref)
    for name in ['sector','compact']:
        w=np.load(HERE/f'{name}_{n}_{f}.npz')
        eq(w['mode'],[M-8,M])
        eq(w['root_xyz'],z['root_xyz'])
        eq(w['seams'],z['seams'])
        test=db(w['amp'])
        eq(rows[name+'_dBsm'],test)
        eq(rows[name+'_dB'],test-ref)
        assert abs(test-ref).max()<1.e-6 and w['residual'].max()<1.e-10
        for x,y in [(w['amp'],old),(w['root'],z['root'][-2:,:,:18])]:
            assert np.linalg.norm(x-y)<1.e-9*np.linalg.norm(y)
        if name=='compact':
            assert w['audit'][:,3].max()<1.e-9
            assert w['kernel_bytes']<z['kernel_bytes']
print('R4 verified 3,456 comparisons per solver over two order limits, all angles and independent-sector root currents.')
