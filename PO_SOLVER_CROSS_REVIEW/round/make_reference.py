"""Reproduce the prior independent reference checks using only NumPy and SciPy.
Tested with NumPy 2.3.5 and SciPy 1.17.0. Use one BLAS thread.
"""
import numpy as np
def contour(s,R,L):
 u=s*(np.pi*R+L)
 t=np.minimum(u/R,np.pi/2)+np.maximum((u-L)/R-np.pi/2,0)
 return R*np.sin(t),R*np.cos(t)+L/2-np.clip(u-np.pi*R/2,0,L),np.sin(t),np.cos(t)
def aux(R,L,f,z,angles,N,P,M,depth=.25):
 k=2*np.pi*f/.299792458
 a=np.radians(angles)
 d=np.stack([np.sin(a),a*0,np.cos(a)],1)
 V=np.stack([np.cos(a),a*0,-np.sin(a)],1)
 H=np.tile([0.,1.,0.],(len(d),1))
 U=np.vstack([V,H]); W=np.vstack([-H,V]); D=np.vstack([d,d])
 ph=2*np.pi*np.arange(P)/P
 r,h,s,c=[v[:,None] for v in contour((np.arange(N)+.5)/N,R,L)]
 def vec(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
 x=vec(r*np.cos(ph),r*np.sin(ph),h)
 T=vec(c*np.cos(ph),c*np.sin(ph),-s)
 A=vec(-np.sin(ph),np.cos(ph),0*r)
 y=x-depth*R*np.cross(T,A)
 rhs=np.concatenate([T@U.T+z*(A@W.T),A@U.T-z*(T@W.T)],0)
 rhs=rhs*(-1)*np.tile(np.exp(1j*k*(x@D.T)),(2,1,1))
 rhs=np.fft.fft(rhs,axis=1)/P
 far=np.fft.ifft(np.concatenate([T@U.T,A@U.T],0)*np.tile(np.exp(1j*k*(y@D.T)),(2,1,1)),axis=1)
 modes=np.arange(-M,M+1)
 K=np.empty((len(modes),2*N,2*N),complex)
 dot=lambda u,v:np.einsum('...j,...j->...',u,v)
 for i in range(0,N,12):
  ids=np.arange(i,min(i+12,N));g=x[ids,0,None,None]-y
  l=np.linalg.norm(g,axis=-1)
  v=g/l[...,None];w=1/(k*l);G=np.exp(-1j*k*l)/l
  for j,p in enumerate((T,A)):
   E=(G*(1-1j*w-w*w))[...,None]*p+(G*(-1+3j*w+3*w*w)*dot(v,p))[...,None]*v
   B=(G*(1-1j*w))[...,None]*np.cross(v,p)
   t=T[ids,0,None,None];b=A[ids,0,None,None]
   for o,u in enumerate((dot(E,t)+z*dot(B,b),dot(E,b)-z*dot(B,t))):
    K[:,ids+o*N,j*N:(j+1)*N]=np.fft.ifft(u,axis=2)[:,:,modes].transpose(2,0,1)
 out=0
 for m,B in zip(modes,K):
  coef=np.linalg.lstsq(B,rhs[:,m],rcond=1e-12)[0]
  out+=np.sum(coef*far[:,m],axis=0)
 return out.reshape(2,-1).T

from scipy.special import spherical_jn as j,spherical_yn as y
def mie(r,f,z=0,N=55):
 k=2*np.pi*f/0.299792458
 x=k*r
 n=np.arange(1,N+1)
 p=x*j(n,x); d=j(n,x)+x*j(n,x,True)
 q=p-1j*x*y(n,x); g=d-1j*(y(n,x)+x*y(n,x,True))
 return 1j*np.sum((-1.)**n*(2*n+1)*((d-1j*z*p)/(g-1j*z*q)-(p+1j*z*d)/(q+1j*z*g)))/(2*k)

def db(x):return 10*np.log10(4*np.pi*abs(x)**2+1e-100)
if __name__=='__main__':
 a=np.array([0,3,10,15,25,35,45,55,65,75,80,85,89,90])
 for z in [0.,.4+.15j]:
  for f in [1,5,10]:
   x=aux(.04,0,f,z,[0,7,25,45,65,82,90,105,130,160,180],72,128,21)
   d=abs(db(x)-db(mie(.04,f,z))).max()
   print('sphere',z,f,'maximum dB error',d)
   assert d<1.e-7
 for name,r,l,z,freqs,grids in [
  ('short',.04,.16,0,[1,5,10],[(144,160,24,.25),(192,192,26,.21)]),
  ('coated',.04,.16,.4+.15j,[1,5,10],[(144,160,24,.25),(192,192,26,.21)]),
  ('long',.075,1.35,0,[1,3],[(360,144,22,.19),(432,160,24,.17)])]:
  prev=None
  for grid in grids:
   x=np.stack([aux(r,l,h,z,90-a,*grid) for h in freqs],1)[...,[1,0]]
   if prev is not None:print(name,'ref change',abs(db(x)-db(prev)).max(axis=(0,2)))
   prev=x
  np.save('ref_'+name+'.npy',x)
