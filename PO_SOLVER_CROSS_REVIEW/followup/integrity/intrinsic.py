"""Diagnostic, closed PEC surfaces only. Require adjacency and preserve the laboratory look basis."""
import numpy as np
from collections import deque
from experiments import proj

def topology(t):
 q,idx=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
 tri=idx.reshape(-1,3)
 if np.any(np.diff(np.sort(tri,axis=1),axis=1)==0):raise ValueError('collapsed face')
 edge=np.stack([np.roll(tri,-1,axis=1),np.roll(tri,1,axis=1)],axis=-1).reshape(-1,2)
 edge.sort(axis=1)
 _,num,cnt=np.unique(edge,axis=0,return_inverse=True,return_counts=True)
 if np.any(cnt!=2):raise ValueError('closed conforming mesh required')
 order=np.argsort(num.ravel()).reshape(-1,2)
 rev=np.empty(edge.shape[0],int)
 rev[order]=order[:,::-1]
 return q,tri,rev.reshape(-1,3)
def valid(t):return np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
def undo(t):
 # Only merge a complete, unambiguous one-to-four split.
 if len(t)%4:return t
 q,i,opp=topology(t)
 other=i.ravel()[opp]
 extend=q[other]
 mid=(extend[:,[1,2,0]]+extend[:,[2,0,1]])*.5
 tol=1e-12*np.linalg.norm(np.ptp(q,axis=0))
 eligible=np.max(abs(mid-t),axis=(1,2))<=tol
 if eligible.sum()<len(t)//4:return t
 group=np.column_stack([np.arange(len(t)),opp//3])
 choices=[set() for _ in group]
 for j in np.flatnonzero(eligible):
  if len(set(group[j]))==4:
   for k in group[j]:choices[k].add(j)
 if any(not s for s in choices):return t
 queue=deque(j for j,s in enumerate(choices) if len(s)==1)
 merged=[];done=np.zeros(len(t),bool)
 while queue:
  j=queue.popleft()
  if done[j]: continue
  if len(choices[j])!=1:return t
  root=next(iter(choices[j]))
  if done[group[root]].any():return t
  done[group[root]]=True
  merged.append(root)
  for k in group[root]:
   for candidate in choices[k].copy():
    for h in group[candidate]:
     choices[h].discard(candidate)
     if len(choices[h])==1: queue.append(h)
 if not done.all():return t
 merged=extend[merged]
 topology(merged)
 if abs(valid(merged).sum()/valid(t).sum()-1)>1e-11:raise ValueError('area changed')
 return merged
def undo_fan(t):
 # A planar fan adds one internal vertex of valence three. Only accept complete, disjoint covers.
 if len(t)%3:return t
 q,i,opp=topology(t)
 groups=np.argsort(i.ravel(),kind='stable')
 val=np.bincount(i.ravel()); offset=val.cumsum()-val; cand=np.flatnonzero(val==3)
 if len(cand)<len(t)//3:return t
 incidence=groups[offset[cand,None]+np.arange(3)]
 faces,sides=incidence//3,incidence%3
 # Fixture uses consistent orientation, and local incident neighbors occur once each.
 near=q[i[faces,(sides+1)%3]]
 d=near-q[cand,None,:]
 dist=np.abs(np.einsum('ni,ni->n',d[:,0],np.cross(d[:,1],d[:,2])))/np.maximum(valid(near),1e-200)
 ok=(dist<=1.e-12*np.linalg.norm(np.ptp(q,axis=0)))&(valid(near)>0)
 if not np.all(np.bincount(faces[ok].ravel(),minlength=len(t))==1):return t
 sides=valid(t)[faces[ok]].sum(1)
 if np.max(abs(sides-valid(near[ok]))/sides)>1e-9:return t
 topology(near[ok])
 return near[ok]
def sort_pts(x):
 y=x.reshape(-1,3)
 q,inv=np.unique(y,axis=0,return_inverse=True)
 tri=np.sort(inv.reshape(-1,3),axis=1)
 tri=tri[np.lexsort(tri[:,::-1].T)]
 return q,tri
def candidate(t,planar=False):
 if planar:
  from planar import regions,canon
  patches=regions(t)
 # Integral of the first two moments over a triangle using the degree-two exact three-point rule.
 q,_,_=topology(t)
 area=valid(t);weight=area/area.sum()
 origin=t[0,0]+np.sum(((t-t[0,0]).mean(axis=1)*weight[:,None]).T.copy(),axis=1)
 mid=(t+t[:,[1,2,0]])/2-origin
 covariance=np.einsum('tci,tcj,t->ij',mid,mid,weight)/3
 values,v=np.linalg.eigh(covariance)
 if values[-1]<1.01*values[-2]:raise ValueError('ambiguous long axis')
 span=values[-1]**.5
 z=v[:,-1]
 p=(q-origin)@z
 if abs(p.max()+p.min())<1e-10*span:raise ValueError('ambiguous signed axis')
 if p.max()<-p.min():z=-z
 r=(q-origin)-np.outer((q-origin)@z,z)
 length=np.linalg.norm(r,axis=1)
 use=np.flatnonzero(length>=length.max()-1e-10*span)
 if not 0<len(use)<=32:raise ValueError('too many roll candidates')
 # Use a binary scale so the quantization spacing itself stays unchanged between solves.
 unit=np.ldexp(1.,int(np.floor(np.log2(span)))-31)
 best=None
 seen=[]
 for j in use:
  x=r[j]/length[j];y=np.cross(z,x)
  if any(np.linalg.norm(xs-x)<1e-12 for xs in seen):continue
  seen.append(x)
  R=np.stack([x,y,z],axis=1)
  pts=(t-origin)@R
  rounded=np.rint(pts/unit).astype(np.int64)
  u,idx=canon(rounded,patches) if planar else sort_pts(rounded)
  key=u.tobytes()+idx.tobytes()
  if len(u)!=len(q):raise ValueError('vertex collision')
  if best is None or key<best:
   best=key; selected=[R];out=u[idx]*unit
  elif key==best:selected.append(R)
 if np.any(valid(out)<=0):raise ValueError('collapsed mesh')
 return out,origin,np.asarray(selected)
def prepare(mesh,U,method='new'):
 t=undo_fan(undo(mesh))
 out,c,frames=candidate(t,method=="planar")
 # Choose among frames that encode identical geometry, per look, never using adjacent requests.
 cand=np.round(U[None,...]@frames[:,None,:,:],11)
 cand[cand==0]=0.
 idx=[min(range(len(frames)),key=lambda h:tuple(cand[h,j].ravel())) for j in range(len(U))]
 W=cand[idx,np.arange(len(U))]
 W[:,0]/=np.linalg.norm(W[:,0],axis=1)[:,None]
 W[:,2]=np.cross(W[:,0],W[:,1])
 W[:,2]/=np.linalg.norm(W[:,2],axis=1)[:,None]
 W[:,1]=np.cross(W[:,2],W[:,0])
 D,B=proj(W)
 return out,D,B,c,len(frames)
