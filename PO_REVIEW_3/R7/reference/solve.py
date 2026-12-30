"""Apply the R1 two-formulation screen to R7's unmodified and filtered round-body results."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
work=Path(sys.argv[1]).resolve()
sys.path[:0]=[str(work),str(HERE.parent),str(HERE.parents[1]/'R1/large')]
from geometry import fixture
from packed import solve
from rocket import refine,measure
i,mm=map(int,sys.argv[2:4])
t,_,r,s,meta=fixture(i)
assert not (meta['rotated'] or meta['moved'])
if meta['binary32']:t=t.astype('f4').astype(float)
before=measure(t)
for _ in range(10):
    lengths=np.linalg.norm(t-np.roll(t,1,1),axis=-1)*1000
    if lengths.max()<=mm+1.e-8:break
    t=refine(t,mm*.001)
else:raise RuntimeError('mesh size did not settle')
np.testing.assert_allclose(before,measure(t),rtol=1e-11,atol=0)
with np.load(HERE.parent/f'cuts_{i}.npz') as z:az,el=z['az'],z['el']
print(i,mm,len(t),flush=True)
for mode in ['efie','cfie']:
    stats=solve(t,1.,4,az,el,1,work,mode=='cfie')
    stats['edge_mm']=np.percentile(lengths,[50,90,100])
    np.savez(HERE/f'{i}_{mm}_{mode}.npz',**stats)
