"""Closed PEC surfaces only. SI units. Returns complex VV HH VH in meters."""
import numpy as np
import ctypes as ct,sys,time
from pathlib import Path
from scipy.linalg import lu_factor,lu_solve
fill=ct.CDLL(str(Path(__file__).with_name('kernel.so').absolute())).fill
D=ct.c_void_p;I=ct.c_int
fill.argtypes=[D,I,I,D,D,I,D,I,D,I,ct.c_double,D];fill.restype=None
def quad(n):
 x,w=np.polynomial.legendre.leggauss(n);x=(1+x)/2
 return np.array([[a,b*(1-a),(1-b)*(1-a),u*v*(1-a)/2] for a,u in zip(x,w) for b,v in zip(x,w)])
def sym(a,w):
 return [[*np.roll([a,a,1-2*a],j),w] for j in range(3)]
q3=np.array(sym(1/6,1/3))
q7=np.array([[1/3,1/3,1/3,.225]]+sym(.470142064105115,.132394152788506)+sym(.101286507323456,.125939180544827))
def grid(a,e):
 az,el=np.meshgrid(np.radians(a),np.radians(e),indexing='ij')
 az,el=az.ravel(),el.ravel()
 R=np.stack([np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)],1)
 H=np.stack([-np.sin(az),np.cos(az),az*0],1)
 return R,np.cross(H,R),H
def mesh(t):
 pts,first,indices=np.unique(t.reshape(-1,3).round(11),axis=0,return_index=True,return_inverse=True)
 idx=indices.reshape(-1,3)
 # Use original float vertices, require each shared edge to be traversed twice in opposite senses.
 a=np.roll(idx,1,1);b=np.roll(idx,-1,1)
 sides,num,ct=np.unique(np.sort(np.stack([a,b],2).reshape(-1,2),1),axis=0,return_inverse=True,return_counts=True)
 assert np.all(ct==2),(np.unique(ct,return_counts=True))
 ed=(num.reshape(-1,3)+1)*np.sign(a-b)
 assert np.max(abs(np.bincount(abs(ed.ravel()),weights=np.sign(ed.ravel()))))==0
 return np.ascontiguousarray(t,dtype=float),np.ascontiguousarray(ed,dtype='i'),len(ct)
def solve(t,a,e,f,nq=8,fine=False):
 t,ed,n=mesh(t);l,v,h=grid(a,e)
 k=2*np.pi*f/.299792458
 far,near,hi=(q7,quad(4),quad(nq)) if fine else (q3,q7,quad(nq))
 print('triangles',len(t),'edges',n,flush=True)
 Z=np.zeros((n,n),complex,order='F')
 now=time.perf_counter()
 fill(t.ctypes.data,len(t),n,ed.ctypes.data,far.ctypes.data,len(far),near.ctypes.data,len(near),hi.ctypes.data,len(hi),k,Z.ctypes.data)
 print('form',time.perf_counter()-now,flush=True)
 lu=lu_factor(Z,overwrite_a=True,check_finite=False)
 print('factor cumulative',time.perf_counter()-now,flush=True)
 B=np.zeros((n,2,len(l)),complex)
 for r,s,u,w in q7:
  x=t[:,0]*r+t[:,1]*s+t[:,2]*u
  phase=np.exp(1j*k*(x@l.T))*w*.5
  for j in range(3):
   for p,b in enumerate([v,h]):
    np.add.at(B[:,p],abs(ed[:,j])-1,((x-t[:,j])@b.T)*phase*np.sign(ed[:,j,None]))
 J=lu_solve(lu,B.reshape(n,-1),check_finite=False).reshape(B.shape)
 F=-np.einsum('iam,ibm->mab',B,J)/(4*np.pi)
 print('end',time.perf_counter()-now,flush=True)
 return F.reshape(len(a),len(e),4)[...,[0,3,1]]
def level(z):return 10*np.log10(4*np.pi*np.abs(z)**2+1e-100)
if __name__=='__main__':
 import trimesh
 from mie_ref import mie
 for f in [1,3]:
  ref=mie(.05,f)
  for n in [1,2,3]:
   t=trimesh.creation.icosphere(n,.05).triangles
   x=solve(t,[0,23,45,85,137,240],[0,20,60],f)
   print(f,n,ref,x[0,0,0],abs(x[...,:2]-ref).max(),abs(level(x[...,:2])-level(ref)).max(),level(x[...,2]).max(),flush=True)
