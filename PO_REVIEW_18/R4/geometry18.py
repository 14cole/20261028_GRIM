"""Fixed physical drawings in meters. Build a second copy for mesh checks."""
import numpy as np
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
R17=ROOT/'PO_REVIEW_17'
R16=ROOT/'PO_REVIEW_16'
R15=ROOT/'PO_REVIEW_15'
def drawings():
    spec=spec_from_file_location('audit_drawing',R15/'R6/geometry.py')
    mod=module_from_spec(spec);spec.loader.exec_module(mod)
    mod.DRAWING['C']=(12.,.254/3,.0254,.127,-.0127/3,.0045)
    return mod
geo=drawings()

def lattice(case,span=12,chord=18,width=3):
    a=geo.lattice(case,span,chord,width)
    radius=.1016
    for k in range(4):
        angle=np.deg2rad(12+90*k)
        start=a[k,0].copy()
        start[:,:,:2]*=(2.+start[:,:,2:]/.254)/3
        end=a[k,-1].copy()
        end[:,:,:2]-=radius/6*np.cos(np.pi/96)*np.array([np.cos(angle),np.sin(angle)])
        r=np.linspace(0,1,span+1)[:,None,None,None]
        a[k]=(1-r)*start+r*end
    return a

def sites(case):
    with np.load(R15/'R5/standard.npz') as a:
        loc=a['loc']
    lattice16=lattice(case,16,32,1)
    tip=lattice16[0,[6,12]].mean(axis=1)[:,[8,16,24]].reshape(-1,3)
    if case=='A':np.testing.assert_allclose(tip,loc[79:],rtol=0,atol=1.e-14)
    else:
        assert case=='C'
        loc[79:]=tip
    return np.ascontiguousarray(loc)

def drawing_check(z,case):
    p=geo.panels(lattice(case))
    np.testing.assert_allclose(z['sides'],p,atol=1.e-12,rtol=0.)
    np.testing.assert_array_equal(z['root_xyz'],geo.boundary(p).round(11))
    u,v=z['ratio']
    for f,w in enumerate([u,v]):
        x=p[:,f]+w[:,None]*(p[:,f+2]-p[:,f])
        np.testing.assert_allclose(x,z['points'][f],atol=1.e-12,rtol=0.)
    assert z['N']==19752 and z['ed'].shape==(13104,3) and z['mask'].sum()==8928
    e=z['ed'][z['mask']].reshape(-1,4,3)[:,:,2]
    np.testing.assert_array_equal(np.sort(e[~np.isin(e,-e)]),np.sort(z['root']))
