"""Same vertices, same boundary, new interior diagonals on disjoint coplanar patches."""
import numpy as np
from intrinsic import topology,valid
def diagonals(t):
 q,i,opp=topology(t)
 nbr=opp//3
 o=q[i.ravel()[opp]]
 a=t;b=np.roll(t,-1,axis=1);c=np.roll(t,1,axis=1)
 ab=b-a;ac=c-a;ad=o-a
 norm=np.cross(ab,ac);norm/=np.linalg.norm(norm,axis=2)[:,:,None]
 dot=lambda x,y:(x*y).sum(2)
 span=np.linalg.norm(np.ptp(q,axis=0))
 ok=abs(dot(norm,ad))<span*1e-13
 # New diagonal lies strictly inside the convex hull, with no slivers.
 ok&=(dot(norm,np.cross(ab,ad))>span**2*1e-9)&(dot(norm,np.cross(ad,ac))>span**2*1e-9)
 out=t.copy()
 chosen=np.zeros(len(t),bool)
 for j,k in zip(*np.nonzero(ok)):
  h=nbr[j,k]
  if chosen[j] or chosen[h]:continue
  chosen[j]=chosen[h]=True
  out[j]=[a[j,k],b[j,k],o[j,k]]
  out[h]=[a[j,k],o[j,k],c[j,k]]
 assert abs(valid(out).sum()/valid(t).sum()-1)<1e-12
 topology(out)
 return out,chosen.sum()//2
