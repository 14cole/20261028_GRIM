"""Frozen B replay and independent D control, in mm apart from returned SI meshes."""
import sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'PO_REVIEW_3/R5'))
from experiments import BLIND,geometry,AZ,carried,db,trial,m
assert BLIND['B']==(274,156,119,81,.31,1.8,47.)
BLIND['D']=(97,84,71,40,-.15,3.5,27.)
N={'B':[(13,7,6,4,1),(19,11,8,6,2),(24,14,11,8,2)],'D':[(10,9,7,4,1),(14,12,10,6,2),(18,16,13,7,2)]}
HALF=.05
def surface_stats(t):
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    return np.linalg.norm(n,axis=1).sum()/2,(n*t[:,0]).sum()/6

def exterior(case,um,level):
    # Build the exterior of the union. Shared corners come from one structured
    # grid. The two removed faces at x=0 have equal areas w*h.
    t,f,el,cut,step=geometry(case,um)
    a,b,w,h,taper,_,_=BLIND[case]
    na,nb,ny,nz,ns=N[case][level] if level>=0 else (1,1,1,1,1)
    x=np.r_[np.linspace(-a,0,na+1),np.linspace(0,b,nb+1)[1:]]
    y=np.linspace(0,w,ny+1)
    z=np.r_[np.linspace(0,h,nz+1),np.linspace(h,h+step,ns+1)[1:]]
    v=np.stack(np.meshgrid(x,y,z,indexing='ij'),axis=-1)
    v[...,0]*=1-taper*v[...,1]/w
    # Each voxel contributes only exposed faces, oriented outward.
    cells=np.ones((na+nb,ny,nz+ns),bool)
    cells[:na,:,nz:]=False
    panels=[]
    for ax in range(3):
        for sign in [-1,1]:
            filled=np.roll(cells,-sign,axis=ax)
            index=[slice(None)]*3
            index[ax]=0 if sign<0 else -1
            filled[tuple(index)]=False
            ids=np.argwhere(cells&~filled)
            ids[:,ax]+=int(sign>0)
            u,q=np.eye(3,dtype=int)[[(ax+sign)%3,(ax-sign)%3]]
            loc=ids[:,None,:]+np.array([u*0,u,u+q,q])
            verts=v[tuple(loc.transpose(2,0,1))]
            panels.append(verts[:,[[0,1,2],[0,2,3]]].reshape(-1,3,3))
    s=np.concatenate(panels)/1000
    area,volume=surface_stats(s)
    original,ov=surface_stats(t)
    analytic=(a*h+b*(h+step))*w*(1-.5*taper)*1e-9
    np.testing.assert_allclose([original-2*w*h*1e-6,ov,analytic],[area,volume,volume],atol=1e-15,rtol=1e-12)
    points=np.unique(s.reshape(-1,3),axis=0)
    assert len(points)-len(s)//2==2
    assert not np.any((s[:,:,0]==0).all(axis=1)&(s[:,:,2].mean(axis=1)<h/1000))
    return s,cut,step,f,el

if __name__=='__main__':
    for c in N:
        for j in range(-1,3):
            t,cut,step,f,e=exterior(c,0,j)
            print(c,j,len(t),cut,f,e,surface_stats(t))
