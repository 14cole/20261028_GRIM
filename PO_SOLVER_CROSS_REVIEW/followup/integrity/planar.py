"""Canonical diagonal choices on flat patches, preserving a verified polygon boundary."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import Delaunay,QhullError
from intrinsic import topology,valid
def regions(t):
 q,i,opp=topology(t)
 raw=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);raw/=np.linalg.norm(raw,axis=1)[:,None]
 similar=np.linalg.norm(np.cross(raw[:,None],raw[opp//3]),axis=2)<1e-9
 row,col=np.nonzero(similar)
 A=coo_matrix((np.ones(len(row)),(row,opp[row,col]//3)),shape=(len(t),len(t)))
 _,lab=connected_components(A,directed=False)
 ids=np.argsort(lab)
 groups=np.split(ids,np.flatnonzero(np.diff(lab[ids]))+1)
 span=np.linalg.norm(np.ptp(q,axis=0))
 return [g for g in groups if len(g)>1 and np.max(abs((t[g]-t[g[0],0])@raw[g[0]]))<1.e-12*span]
def boundary(tri):
 e=np.stack([tri,np.roll(tri,-1,axis=1)],axis=2).reshape(-1,2)
 e.sort(axis=1)
 line,counts=np.unique(e,axis=0,return_counts=True)
 return line[counts==1] if np.max(counts)<=2 else None
def canon(x,patches):
 q,inv=np.unique(x.reshape(-1,3),axis=0,return_inverse=True)
 tri=inv.reshape(-1,3)
 for ids in patches:
  old=tri[ids];idx=np.unique(old)
  p=q[idx].astype(float);p-=p[0]
  # Stable projection chosen from extrema on this plane.
  a=p[np.argmax((p*p).sum(1))]
  n=np.cross(a,p);normal=n[np.argmax((n*n).sum(1))]
  uv=np.delete(p,np.argmax(abs(normal)),axis=1)
  try:new=idx[Delaunay(uv).simplices]
  except QhullError:continue
  if len(new)>len(old):
   # Clip exterior Delaunay triangles by polygon parity, preserving holes.
   edges=np.searchsorted(idx,boundary(old))
   p0,p1=uv[edges[:,0]],uv[edges[:,1]]
   dx,dy=(p1-p0).T
   x,y=uv[np.searchsorted(idx,new)].mean(axis=1).T
   above=(p0[:,1]>y[:,None])!=(p1[:,1]>y[:,None])
   xcut=p0[:,0]+(y[:,None]-p0[:,1])*dx/np.where(dy==0,1,dy)
   new=new[np.count_nonzero(above&(xcut>x[:,None]),axis=1)%2==1]
  if len(new)!=len(old):continue
  if not np.array_equal(boundary(old),boundary(new)):continue
  if not np.array_equal(np.unique(new),idx):continue
  tri[ids]=new
 tri.sort(axis=1)
 return q,tri[np.lexsort(tri[:,::-1].T)]
