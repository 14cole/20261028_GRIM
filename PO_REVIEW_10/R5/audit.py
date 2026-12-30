"""Verify that the triangular and quadrilateral inputs describe the same drawing."""
from pathlib import Path
from types import SimpleNamespace
import sys
import numpy as np
import pandas as pd
from drawing import HERE,REPO,SPECS,change,setup_whole
sys.path.insert(0,str(REPO/'PO_REVIEW_6/R7'))
import long
long.configure()
change(SimpleNamespace(geo=long.g,long=long))
def check():
    tri=long.g.exterior('full',3)
    v,ix=np.unique(tri.reshape(-1,3).round(11),axis=0,return_inverse=True)
    ix=ix.reshape(-1,3)
    pairs=np.stack((ix,np.roll(ix,1,axis=1)),axis=2).reshape(-1,2)
    assert len(np.unique(pairs,axis=0))==len(pairs)
    _,counts=np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True)
    assert np.all(counts==2) and len(v)-len(counts)+len(ix)==2
    assert np.array_equal(np.unique(ix),np.arange(len(v)))
    assert np.linalg.det(tri).sum()>0
    np.testing.assert_allclose(np.ptp(v[:,2]),2.4384)
    a,h,z0,z1,s,t=SPECS
    p=.1016/.024/1000
    tip=long.radius(.127)*np.cos(np.pi/96)+p*h
    corners=[]
    for j in range(4):
        angle=np.deg2rad(a+90*j)
        u=np.array([np.cos(angle),np.sin(angle),0])
        w=np.array([-np.sin(angle),np.cos(angle),0])
        for end,z in enumerate((z0,z1)):
            for side in [-.5,.5]:
                dest=tip*u+(p*s+.001*t*side)*w+[0,0,p*z]
                reference_z=.0508 if end==0 else .2032
                beta=angle+side*np.pi/48
                root=long.radius(reference_z)*np.array([np.cos(beta),np.sin(beta),0])+[0,0,reference_z]
                for label,x in [('root',root),('tip',dest)]:
                    assert np.linalg.norm(v-x,axis=1).min()<2.e-10
                    corners.append(dict(arm=j,station=end,side=side,location=label,x_m=x[0],y_m=x[1],z_m=x[2]))
    whole=setup_whole()
    for n,M in [(20,96),(24,96),(20,192)]:
        _,_,fin,*_=whole.make(n,M)
        for q in corners[:8]:
            x=[q[s] for s in ['x_m','y_m','z_m']]
            assert np.linalg.norm(fin.reshape(-1,3)-x,axis=1).min()<2.e-10
    return len(tri),pd.DataFrame(corners)
if __name__=='__main__':
    n,d=check()
    d.to_csv(HERE/'drawing.csv',index=False)
    print('Closed tab geometry with all 32 root and tip corners,',n,'triangles.')
