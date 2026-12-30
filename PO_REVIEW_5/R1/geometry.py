"""Finite-thickness PEC targets. Coordinates in meters. Cylinder axis z."""
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
R=.020
ANGLE=np.pi/24
AZ=np.arange(0.,360.,5.)
EL=np.array([0.,15.,35.])
# blade count, azimuth of first blade, span, root endpoints, tip endpoints in mm.
CASES={'one':(1,0,20,-10,10,-10,10),'pair':(2,30,30,-10,10,-19,-5),
       'four':(4,0,15,-20,0,-21,-9)}

def layout(key,n):
    nf,theta,h,l,u,a,b=CASES[key]
    sector=2*np.pi/nf
    start=np.deg2rad(theta)
    N=12*n//nf
    across=max(1,(n+1)//2)
    local=np.r_[np.linspace(-ANGLE,ANGLE,across+1)[:-1],np.linspace(ANGLE,sector-ANGLE,N-across+1)[:-1]]
    return start+np.arange(nf)*sector,(start+np.arange(nf)[:,None]*sector+local).ravel(),across

def exterior(key,n,flip=False,*,bare=False):
    angles,phi,nw=layout(key,n)
    nf,theta,h,l,u,a,b=CASES[key]
    sides=len(phi)
    z=np.linspace(-.030,.030,6*n+1)
    k0,k1=(l+30)*n//10,(u+30)*n//10
    tips=np.linspace(a,b,k1-k0+1)/1000
    def wall(i,j,r=R):
        p=phi[i%sides]
        return np.array([r*np.cos(p),r*np.sin(p),z[j]])
    tri=[]
    def panel(a,b,c,d,reverse=False):
        pair=[[a,b,d],[b,c,d]] if flip else [[a,b,c],[a,c,d]]
        tri.extend([t[::-1] for t in pair] if reverse else pair)
    # A through-cut on each root removes the wall from the physical exterior.
    rad=np.linspace(0,R,2*n+1)
    for i in range(sides):
        for j in range(6*n):
            if not bare and i%(sides//nf)<nw and k0<=j<k1:
                continue
            panel(wall(i,j),wall(i+1,j),wall(i+1,j+1),wall(i,j+1))
        for j in (0,6*n):
            t=[wall(i,j,0),wall(i,j,rad[1]),wall(i+1,j,rad[1])]
            tri.append(t if j else t[::-1])
            for r,s in zip(rad[1:],rad[2:]):
                panel(wall(i,j,r),wall(i,j,s),wall(i+1,j,s),wall(i+1,j,r),not j)
    nx=round(h*n/10)
    for m,p in enumerate(angles if not bare else []):
        dx=np.array([np.cos(p),np.sin(p)])
        def v(i,j,k):
            e=wall(m*(sides//nf)+j,k)
            e[:2]+=i/nx*(h*.001+R*np.cos(ANGLE)-e[:2]@dx)*dx
            e[2]+=i/nx*(tips[k-k0]-e[2])
            return e
        for i in range(nx):
            for k in range(k0,k1):
                for j in (0,nw):
                    panel(v(i,j,k),v(i+1,j,k),v(i+1,j,k+1),v(i,j,k+1),j==nw)
            for j in range(nw):
                for k in (k0,k1):
                    panel(v(i,j,k),v(i+1,j,k),v(i+1,j+1,k),v(i,j+1,k),k==k0)
        for k in range(k0,k1):
            for j in range(nw):
                panel(v(nx,j,k),v(nx,j+1,k),v(nx,j+1,k+1),v(nx,j,k+1))
    return np.ascontiguousarray(np.round(tri,14))

def junction(t,ed):
    # One outward half basis per line element on the fin side of the root.
    fin=np.linalg.norm(t[:,:,:2],axis=2).max(axis=1)>R+1.e-9
    e=np.roll(t,1,axis=1)
    g=np.roll(t,-1,axis=1)
    keep=fin[:,None] & (abs(np.linalg.norm(e[:,:,:2],axis=2)-R)<1.e-9) & (abs(np.linalg.norm(g[:,:,:2],axis=2)-R)<1.e-9)
    pair=np.stack([e[keep],g[keep]],axis=1).round(11)
    xyz=np.array([sorted(map(tuple,q)) for q in pair]).reshape(-1,2,3)
    order=np.lexsort(xyz.reshape(len(pair),6).T[::-1])
    return ed[keep][order],xyz[order]
