"""Evaluate redundant numerical frames near symmetry ties and blend the same physical fields."""
import numpy as np
from intrinsic import candidate,proj
from experiments import phase,m
def blend(t,U,f):
 pts,c,R=candidate(t)
 cand=np.round(U[None,...]@R[:,None,:,:],11)
 cand[cand==0]=0.
 distance=cand[:,:,0,0]-np.min(cand[:,:,0,0],axis=0)
 weights=.5*(1+np.cos(np.pi*np.clip(distance/.001,0,1)))
 weights/=weights.sum(axis=0)
 h,j=np.nonzero(weights>0)
 W=cand[h,j]
 W[:,0]/=np.linalg.norm(W[:,0],axis=1)[:,None]
 W[:,2]=np.cross(W[:,0],W[:,1]); W[:,2]/=np.linalg.norm(W[:,2],axis=1)[:,None]
 W[:,1]=np.cross(W[:,2],W[:,0])
 D,B=proj(W)
 H=m.MeshBody(m.MeshShape(pts))
 field=H.fields(D,f,workers=1)
 J=field[:,:,[0,2,2,1]].reshape(len(D),len(f),2,2)
 out=np.einsum('nai,nfab,nbj->nfij',B,J,B).reshape(len(D),len(f),4)[:,:,[0,3,1]]
 data=np.zeros((len(U),len(f),3),complex)
 np.add.at(data,j,out*weights[h,j,None,None])
 return data*phase(U,c,f),len(j)
