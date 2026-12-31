"""Audit the three archived input geometries and their common vertex indexing."""
import importlib,sys
import importlib.util
import numpy as np
import pandas as pd
from candidate import HERE,ROOT,half_taper,widen_disk
sys.path.insert(0,str(ROOT/'PO_REVIEW_6/R7'))
import long

def cylinder():
    spec=importlib.util.spec_from_file_location('oldcyl',ROOT/'PO_REVIEW_15/R4/candidate.py')
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    return old.cylinder

def generate(case,tag):
    importlib.reload(long.g)
    importlib.reload(long)
    long.configure()
    if tag=='cylinder':cylinder()(long,case)
    elif tag=='half':half_taper(long,case)
    elif case=='B':
        long.g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
        long.g.TIP_MM=4/long.factor
    v=long.g.exterior('full',3)
    f=long.g._fins.copy()
    assert len(v)=={'A':14752,'B':15072}[case]
    return v,f

def topology(t):
    _,ix=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    ix=ix.reshape(-1,3)
    e=np.stack([ix,np.roll(ix,1,axis=1)],axis=-1).reshape(-1,2)
    assert np.all(e[:,0]!=e[:,1])
    unique,count=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
    assert np.all(count==2) and ix.max()+1-len(unique)+len(t)==2
    key=lambda q:q[:,0]*(ix.max()+1)+q[:,1]
    np.testing.assert_array_equal(np.sort(key(e)),np.sort(key(e[:,::-1])))

def check_fin(v,case,slope,tab=True):
    # Reconstruct roots and tips in SI units directly from the drawing.
    b=case=='B'
    c=(19 if b else 12)+90*np.arange(4)
    span=(22 if b else 18)*.1016/24
    offset=.00125*.1016/.024 if b else 0.
    half=.002 if b else .0025
    z=np.array([.0127,.1143]) if b else np.array([4,22])*.1016/24
    radius=lambda x:.1016*(1-slope*(1-x/.254)/3)
    r=radius(.127)*np.cos(np.pi/96)+span
    u=v.reshape(-1,3)
    x,y=u[:,:2].T
    for phi in np.radians(c if tab else c[:1]):
        normal=x*np.cos(phi)+y*np.sin(phi)
        tan=-x*np.sin(phi)+y*np.cos(phi)
        tip=np.isclose(normal,r,atol=1.e-10,rtol=0.)
        assert abs(normal.max()-r)<1.e-10 and tip.any()
        np.testing.assert_allclose([tan[tip].min(),tan[tip].max()],[offset-half,offset+half],rtol=0,atol=1.e-10)
        np.testing.assert_allclose([u[tip,2].min(),u[tip,2].max()],z,rtol=0,atol=1.e-10)
        for ang in [phi-np.pi/96,phi+np.pi/96]:
            for h in np.linspace(.0508,.2032,10 if tab else 33):
                p=[radius(h)*np.cos(ang),radius(h)*np.sin(ang),h]
                assert np.linalg.norm(u-p,axis=1).min()<1.e-10
    return r

def audit():
    rows=[]
    for case in 'AB':
        ends=[]
        for name,slope in [('taper',1.),('cylinder',0.),('half',.5)]:
            t,f=generate(case,name)
            topology(t)
            if not ends:mask=f
            else:np.testing.assert_array_equal(f,mask)
            tip=check_fin(t[f],case,slope)
            ends.append(t)
        mid=ends[-1];mean=(ends[0]+ends[1])/2
        gap=np.linalg.norm(mid-mean,axis=-1)
        assert gap.max()<1.e-12
        widen_disk(long)
        other=long.g.exterior('full',3)
        topology(other)
        np.testing.assert_array_equal(long.g._fins,f)
        same=mid[:,:,2].max(1)>0.
        np.testing.assert_array_equal(mid[same],other[same])
        assert not np.array_equal(mid[~same],other[~same])
        for part,active in [('fin',f),('wall',(~f)&same),('disk',~same)]:
            rows.append(dict(case=case,part=part,triangles=active.sum(),max_midpoint_gap_m=gap[active].max(),
                 tip_position_m=tip,uniform_change_m=np.linalg.norm(mid[active]-other[active],axis=-1).max()))
    return pd.DataFrame(rows)
if __name__=='__main__':print(audit().to_string(index=False))
