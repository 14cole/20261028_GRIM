"""Same ogive as R13. Extend the cylinder all the way to the aft disk."""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def cylinder(long,drawing):
    assert drawing in ['A','B']
    r0=long.radius
    def radius(z):
        z=np.asarray(z)
        return np.where(z<=1.8288,.1016,r0(z))
    long.radius=long.g.skin=radius
    # The review vehicle fixture locates the aft rim in a 24 mm radius frame.
    # Move the old 16 mm rim to 24 mm so the first root row stays at 50.8 mm.
    import inspect
    src=inspect.getsource(long.original_exterior)
    assert "abs(rings[:,0]-.016)+rings[:,1]" in src
    src=src.replace("abs(rings[:,0]-.016)+rings[:,1]","abs(rings[:,0]-.024)+rings[:,1]")
    exec(src,vars(long.g))
    long.original_exterior=long.g.exterior
    long.g.exterior=long.exterior
    if drawing=='B':
        long.g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
        long.g.TIP_MM=4/long.factor
    for j in (3,6,16):
        r,z=long.profile(j).T
        ends=(z<=1.8288)&(z>1.e-10)
        np.testing.assert_allclose(r[ends],.1016,atol=1e-14,rtol=0)
        assert np.isclose(r[ends][0],.1016) and z[-1]==2.4384 and r[-1]==0

def widen_disk(long):
    # Eliminate one oversized radial interval on the larger flat closing disk.
    # The coupled solver uses the same number of radial intervals as R13.
    source=long.profile
    def profile(n):
        x=source(n)
        x[(x[:,1]==0)&(x[:,0]<.1016),0]*=1.5
        r=x[x[:,1]==0,0]
        np.testing.assert_allclose(r,np.linspace(0,.1016,len(r)),atol=1.e-14,rtol=0)
        return x
    long.profile=profile

def run(drawing,which):
    sys.path.insert(0,str(ROOT/'PO_REVIEW_9/R2'))
    import run
    cylinder(run.long,drawing)
    widen_disk(run.long)
    run.base=run.long.original_exterior
    tag={'T':'wall','F':'reverse'}[which]
    run.prepare(3,tag)
    run.solve.HERE=HERE
    run.solve.run(6,16,drawing+'_'+which)

if __name__=='__main__':run(*sys.argv[2:4])
