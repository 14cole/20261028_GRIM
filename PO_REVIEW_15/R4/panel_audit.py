"""Check the actual tip drawings and quantify the surface change under diagonal flips."""
import importlib
import sys
import numpy as np
import pandas as pd
from candidate import ROOT,cylinder,widen_disk
sys.path.insert(0,str(ROOT/'PO_REVIEW_6/R7'))
import long

def check_tip(tri,case):
    """Compare extrema of each tip rectangle in its local cylindrical frame."""
    b=case=='B'
    center=(19 if b else 12)+90*np.arange(4)
    span=(22 if b else 18)*.1016/24
    shift=.00125*.1016/.024 if b else 0.
    half=.002 if b else .0025
    z=np.array([.0127,.1143]) if b else np.array([4,22])*.1016/24
    r=.1016*np.cos(np.pi/96)+span
    for phi in np.radians(center):
        xy=tri.reshape(-1,3)
        x,y=xy[:,:2].T
        u=x*np.cos(phi)+y*np.sin(phi)
        v=-x*np.sin(phi)+y*np.cos(phi)
        tip=np.isclose(u,r,atol=1.e-10,rtol=0.)
        assert abs(u.max()-r)<1.e-10 and tip.any()
        np.testing.assert_allclose([v[tip].min(),v[tip].max()],[shift-half,shift+half],rtol=0,atol=1.e-10)
        np.testing.assert_allclose([xy[tip,2].min(),xy[tip,2].max()],z,rtol=0,atol=1.e-10)

def tab(case):
    before=long.g.exterior('full',3)
    fin=long.g._fins.copy()
    check_tip(before[fin],case)
    widen_disk(long)
    after=long.g.exterior('full',3)
    np.testing.assert_array_equal(long.g._fins,fin)
    same=before[:,:,2].max(1)>0.
    np.testing.assert_array_equal(before[same],after[same])
    assert not np.array_equal(before[~same],after[~same])
    for t in [before,after]:
        # Every edge on the closed STL has two opposite traversals.
        _,ix=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
        ix=ix.reshape(-1,3)
        e=np.stack([ix,np.roll(ix,1,axis=1)],axis=-1).reshape(-1,2)
        assert np.all(e[:,0]!=e[:,1])
        unique,count=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
        assert np.all(count==2) and ix.max()+1-len(unique)+len(t)==2
        key=lambda q:q[:,0]*(ix.max()+1)+q[:,1]
        np.testing.assert_array_equal(np.sort(key(e)),np.sort(key(e[:,::-1])))

def panels(flip):
    # The seam remap and axial subdivisions affect only non-fin triangles.
    t=long.g.exterior('full',6,flip,pad=1)
    t=t[long.g._fins].reshape(-1,2,3,3)
    a,b=t[:,0],t[:,1]
    matches=(a[:,:,None,:]==b[:,None,:,:]).all(-1)
    shared=matches.any(-1)
    assert np.all(shared.sum(-1)==2)
    diag=a[shared].reshape(-1,2,3)
    orphan=np.stack([a[~shared],b[~matches.any(1)]],axis=1)
    area=.5*np.cross(t[:,:,1]-t[:,:,0],t[:,:,2]-t[:,:,0])
    return t,diag,orphan,area

def audit():
    rows=[]
    for aft in ['taper','cylinder']:
        for case in ['A','B']:
            importlib.reload(long.g)
            importlib.reload(long)
            long.configure()
            if aft=='cylinder':
                cylinder(long,case)
                tab(case)
            elif case=='B':
                long.g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
                long.g.TIP_MM=4/long.factor
            t,p,q,area=panels(False)
            f,u,v,areaF=panels(True)
            # The two meshes cover the same panel corners with opposite diagonals.
            assert np.all((p==v).all((1,2))|(p==v[:,::-1]).all((1,2)))
            assert np.all((q==u).all((1,2))|(q==u[:,::-1]).all((1,2)))
            if aft=='cylinder':check_tip(t,case)
            normal=area.sum(1)
            np.testing.assert_allclose(normal,areaF.sum(1),atol=1.e-14,rtol=0)
            normal/=np.linalg.norm(normal,axis=1)[:,None]
            gap=abs(np.sum((p.mean(1)-u.mean(1))*normal,axis=1))
            # In each radial strip the generator emits 18 x 2 side panels then
            # 3 x 2 end panels. It closes each fin with 18 x 3 tip panels.
            labels=np.tile((['sides']*36+['ends']*6)*(9 if case=='A' else 11)+['tip']*54,4)
            assert len(labels)==len(t)
            for part in ['sides','ends','tip']:
                mask=labels==part
                rows.append(dict(case=case,aft=aft,part=part,panels=mask.sum(),
                    T_area_m2=np.linalg.norm(area[mask],axis=2).sum(),
                    F_area_m2=np.linalg.norm(areaF[mask],axis=2).sum(),
                    max_normal_gap_mm=1.e3*gap[mask].max(),
                    over_1_nm=(gap[mask]>1.e-9).sum()))
    return pd.DataFrame(rows)
