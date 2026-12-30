"""Bisect the disk and unprotected taper cells while preserving every root trace."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R1'))
import stream
from stream import mesh,whole
def new_model():
    a,lo=mesh.profile(32)
    f=mesh.profile(56)[0]
    x=np.vstack([a[a[:,1]<=.254],f[f[:,1]>.254]])
    assert len(x)==872
    hi=lo+32
    ids=np.r_[0:lo-1,hi+1:68]
    assert len(ids)==34
    m=(x[ids]+x[ids+1])/2
    y=np.insert(x,ids+1,m,axis=0)
    j=lo+sum(ids<lo)
    np.testing.assert_array_equal(y[j-1:j+34],x[lo-1:hi+2])
    # The first and last segments next to each root have identical endpoints.
    prior=mesh.profile
    try:
        mesh.profile=lambda *args,**kw:(y,j)
        model=mesh.make(32,96,radial=16)
    finally:mesh.profile=prior
    old=mesh.make(32,96,radial=16)
    for k in [2,3]:np.testing.assert_array_equal(model[k],old[k])
    np.testing.assert_array_equal(model[0][:,102:],mesh.strip(x,96,10.125)[0][:,68:])
    model[-1].update(root_count=32,span=16,target_n=56,compact=False,frozen=102)
    return model
if __name__=='__main__':
    model=new_model()
    print(model[-1],flush=True)
    if len(sys.argv)>1:
        stream.make=lambda *args,**kwargs:model
        np.savez_compressed(HERE/'aft.npz',**stream.run(sys.argv[1],32,16,56))
