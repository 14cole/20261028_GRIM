import numpy as np,time,sys,csv,resource
from pathlib import Path
from fixture import model,A,E
from GRIM_Backend.po.calculation import mesh_estimate as m
from GRIM_Backend.geometry.surface import read_surface_blocks
from ghost_backend.assembly.fields import radar_frame_basis

def frame(a,e):
 x,y=np.meshgrid(np.radians(a),np.radians(e),indexing='ij')
 x=x.ravel(); y=y.ravel()
 d=np.stack([np.cos(x)*np.cos(y),np.sin(x)*np.cos(y),np.sin(y)],1)
 h=np.stack([-np.sin(x),np.cos(x),np.zeros_like(x)],1)
 return np.stack([d,np.cross(h,d),h],1)
def rot(axis,g):
 u=np.array(axis,dtype=float)
 u/=np.linalg.norm(u)
 K=np.cross(u,np.eye(3))
 s,c=np.sin(np.deg2rad(g)),np.cos(np.deg2rad(g))
 return np.eye(3)+s*K+(1-c)*(K@K)
def quarter(t):
 a,b,c=t.transpose(1,0,2);d,e,f=(a+b)/2,(b+c)/2,(c+a)/2
 return np.vstack([np.stack(p,axis=1) for p in [(a,d,f),(b,e,d),(c,f,e),(d,e,f)]])
def fan(t):
 p=np.random.default_rng(1729).dirichlet([2,2,2],len(t));p[::7]=[.2,.79999,.00001]
 point=np.einsum('ij,ijk->ik',p,t)
 return np.vstack([np.stack([t[:,i],t[:,(i+1)%3],point],1) for i in [0,1,2]])
def get(k):
 if k=='rocket':
  t=read_surface_blocks(str(Path(m.__file__).parents[1]/'example'/'rocket.exo'))[0]*.0254
  a=np.array([0.,3,12,30,45,60,81,89,90,144,222,265,270,310])
  e=[0,20,60];f=[1,5,10]
 else:t=model(k,1);a=A;e=E;f=[1,3]
 return t,a,e,np.array(f)
def variant(t,a,e,mode):
 R=np.eye(3)
 d=np.zeros(3)
 if mode=='turned':R=rot([0,0,1],33)
 if mode=='moved':d=np.array([1.,2.,3.])
 if mode=='random':t=t[np.random.default_rng(2).permutation(len(t))]
 if mode=='quarter':t=quarter(t)
 if mode=='diagonal':
  from diagonal import diagonals
  t,n=diagonals(t);print('flipped',n,flush=True)
 if mode=='fan':t=fan(t)
 if mode=='compound':
  R=rot([2,7,11],47)
  d=np.array([.37,-1.35,2.28])
  t=quarter(t)
  t=t[np.random.default_rng(4).permutation(len(t))]
 return t@R+d,frame(a,e)@R,d,R
def phase(U,c,f):return np.exp(4j*np.pi*(U[:,0]@c)[:,None,None]*f[:,None]/.299792458)
def raw(t,U,a,e,mode):
 if mode!='compound':
  D,B=radar_frame_basis(a+(33 if mode=='turned' else 0),e,90)
 else:D,B=proj(m.to_axis_frame(U))
 return m.to_axis_frame(t),D,B,0*U[0,0],1
def proj(W):
 D=W[:,0]
 return D,np.stack(m._pol_unit_vectors(D),1)@W[:,1:].transpose(0,2,1)
def run(k,method,modes):
 t,a,e,f=get(k)
 for mode in modes:
  mesh,U,d,R=variant(t,a,e,mode)
  tic=time.process_time()
  if method=='raw':pts,D,B,c,n=raw(mesh,U,a,e,mode)
  else:
   import intrinsic
   pts,D,B,c,n=intrinsic.prepare(mesh,U,method)
  pre=time.process_time()-tic
  S=m.MeshShape(pts); H=m.MeshBody(S); ed=H.edges_at(f)
  setup=time.process_time()-tic-pre
  field=H.fields(D,f,workers=1,edges=ed)
  J=field[:,:,[0,2,2,1]].reshape(len(D),len(f),2,2)
  z=np.einsum('nai,nfab,nbj->nfij',B,J,B).reshape(len(D),len(f),4)[:,:,[0,3,1]]
  data=(z*phase(U,c,f)).reshape(len(a),len(e),len(f),3)
  total=time.process_time()-tic
  np.savez(k+'_'+method+'_'+mode+'.npz',amp=data,phase=phase(U,d,f).reshape(len(a),len(e),len(f),1),counts=[len(mesh),len(pts),len(H._corners),len(H._traced),len(H._bounces.corners),len(ed.length),n],timing=[pre,setup,total-pre-setup,total],rss=resource.getrusage(0).ru_maxrss/1024)
  print(k,method,mode,len(pts),n,len(H._corners),len(H._traced),len(H._bounces.corners),pre,setup,total,flush=True)
if __name__=='__main__':
 for k in sys.argv[2].split(','):run(k,sys.argv[1],sys.argv[3:] or ['original','turned','moved','random','quarter','compound','fan'])
