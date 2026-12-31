"""Keep the full-size ogive and halve the original taper slope."""
from pathlib import Path
import inspect
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
R=.1016
RIM=R*5/6

def half_taper(long,drawing):
    assert drawing in ('A','B')
    r0=long.radius
    def radius(z):
        z=np.asarray(z)
        return np.where(z<=.254,R*(5+z/.254)/6,r0(z))
    long.radius=long.g.skin=radius
    # The original vehicle fixture locates the rim in a 24 mm radius frame.
    # The root starts at 50.8 mm on the physical hull in both drawings.
    src=inspect.getsource(long.original_exterior)
    before='abs(rings[:,0]-.016)+rings[:,1]'
    assert src.count(before)==1
    src=src.replace(before,'abs(rings[:,0]-.020)+rings[:,1]')
    exec(src,vars(long.g))
    long.original_exterior=long.g.exterior
    long.g.exterior=long.exterior
    if drawing=='B':
        long.g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
        long.g.TIP_MM=4/long.factor
    for j in (3,6,16):
        r,z=long.profile(j).T
        k=np.flatnonzero(z==0)[-1]
        np.testing.assert_allclose(r[k:],(r0(z[k:])+np.where(z[k:]<=.254,R,r0(z[k:])))/2,
                                   atol=2.e-14,rtol=0)
        assert np.isclose(r[k],RIM) and z[-1]==2.4384 and r[-1]==0

def widen_disk(long):
    # Reference and coupled meshes have uniformly spaced disk rings.
    source=long.profile
    def profile(n):
        x=source(n)
        k=np.flatnonzero(x[:,1]==0)[-1]
        x[:k,0]*=1.25
        np.testing.assert_allclose(x[:k+1,0],np.linspace(0,RIM,k+1),atol=1.e-14,rtol=0)
        return x
    long.profile=profile
