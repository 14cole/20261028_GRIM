"""SI dimensions and independent checks on the coupled trial."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREV=ROOT/'PO_REVIEW_18'
sys.path.insert(0,str(PREV/'R4'))
import geometry18 as old
R=.1016
U=R/24
TIP=.0048
LENGTH=1.6764
NOSE=.4064
FINS={'D':(19,5,24,.5),'S':(19.5,5,24,.5),'O':(19,5,24,.75),'K':(19,5,24.5,.5)}
TAGS=('D3','D5','D7','S5','O5','K5')
SPACES=('T12','G12')
TESTS={'plain':(0.,()),'W1':(1.,tuple(range(48))),'strong':(10.,tuple(range(48)))}
def radius(z):
    z=np.asarray(z)
    rho=(NOSE**2+R**2)/(2*R)
    p=np.maximum(0.,z-1.27)
    return np.where(z<=.254,R*(2+z/.254)/3,np.maximum(0.,R-p*p/(rho+np.sqrt(rho*rho-p*p))))
def profile(n):
    z=np.r_[np.linspace(0,.254,5*n+1),np.linspace(.254,1.27,20*n+1)[1:],
            np.linspace(1.27,LENGTH,8*n+1)[1:]]
    r=radius(z);r[-1]=0.
    disk=np.linspace(0,2*R/3,round(4*n/3)+1)[:-1]
    return np.column_stack([np.r_[disk,r],np.r_[disk*0,z]])
def register(case):
    s,a,b,d=FINS[case]
    old.geo.DRAWING[case]=(12.,s*U,a*U,b*U,d*U,TIP)
def sites(case):
    register(case)
    loc=old.sites('A')
    z=loc[:79,2]
    znew=z*(LENGTH/2.4384)
    loc[:79,:2]*=(radius(znew)/old.geo.skin(z))[:,None]
    # Account for the original aft taper as well as the rounded nose.
    tail=z<=.254
    loc[:79,:2][tail]*=(3/(2+z[tail]/.254))[:,None]
    loc[:79,2]=znew
    loc[79:]=old.lattice(case,16,32,1)[0,[6,12]].mean(axis=1)[:,[8,16,24]].reshape(-1,3)
    fractions=np.linalg.norm(loc[:79,:2],axis=1)/radius(znew)
    np.testing.assert_allclose(fractions,np.r_[np.tile(np.repeat([.59,.78],[8,16]),2),np.full(31,.47)],atol=1.e-13,rtol=0)
    return np.ascontiguousarray(loc)
def check(z,case):
    register(case)
    old.drawing_check(z,case)
    np.testing.assert_allclose(z['loc'],sites(case),atol=2.e-14,rtol=0)
    with np.load(PREV/'R4/center.npz') as a:
        np.testing.assert_allclose(z['t'][:4176],a['t'][:4176],atol=1.e-12,rtol=0)
        np.testing.assert_array_equal(z['root_xyz'],a['root_xyz'])
    assert z['t'].shape==(13104,3,3)
    assert np.min(radius(z['loc'][:79,2])-np.linalg.norm(z['loc'][:79,:2],axis=1))>.004
    return True
