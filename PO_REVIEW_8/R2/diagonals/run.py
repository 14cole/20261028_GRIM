"""Distinguish changes of the wall discretization from changes at the fins."""
from pathlib import Path
import sys
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
import solve
long=solve.ds.long
base=long.original_exterior
part=sys.argv[2]
def exterior(key,n,flip=False,**kw):
    assert not flip
    a=base(key,n,False,**kw)
    fin=long.g._fins.copy()
    b=base(key,n,True,**kw)
    np.testing.assert_array_equal(fin,long.g._fins)
    use=fin if part=='fins' else ~fin
    def vertices(v):
        return np.unique(v.reshape(-1,3),axis=0)
    np.testing.assert_array_equal(vertices(a[use]),vertices(b[use]))
    if part=='wall':
        # Pairs of triangles form planar trapezoids on the conical wall.
        v=a[use].reshape(-1,6,3)
        h=np.linalg.svd(v-v.mean(axis=1,keepdims=True),compute_uv=False)
        assert h[:,-1].max()<2e-12
    a[use]=b[use]
    return a
assert part in ('wall','fins')
long.original_exterior=exterior
solve.HERE=here
solve.run(6,16,part)
