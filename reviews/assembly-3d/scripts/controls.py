"""Numerical audit against identities, full matrix solution and direct look evaluations."""
from mom import *
from solid import mesh
import sys
k=2*np.pi*.45e9/299792458
q=1
def residuals(geom,k):
 T,P,_,_=topology([geom]);Z=impedance(T,P,k,1)
 az=np.array([16.,72.,110.,167.,258.,280.])
 d,V,H=looks(az,[0,15,30]);B=excitation(T,P,k,d,V,H)
 Y=la.solve(Z,B)
 print('Linear residual',la.norm(Z@Y-B)/la.norm(B))
 fwd=-np.einsum('ij,ij->j',B.conj(),Y)
 ext=-4*np.pi/k*fwd.imag
 # Integrate the outgoing transverse field in all directions using independent
 # 32-point Gauss Legendre over sin(elevation), 64 equally spaced azimuths.
 w,dw=np.polynomial.legendre.leggauss(32)
 dirs=looks(np.arange(64)*360/64,np.rad2deg(np.arcsin(w)))
 b=excitation(T,P,k,*dirs)
 farpower=abs(b.T@Y)**2
 tot=(np.tile(dw,128)@farpower)*(2*np.pi/64)
 print('Extinction min max',ext.min(),ext.max(),'optical theorem largest rel',abs(tot/ext-1).max(),flush=True)
def control():
 M=[mesh('swept',v,'straight',0) for v in ['none','near']]
 ang=[0,13,41,88,124,181,262,323];el=[0,15,30]
 V,F=M[1];offset=np.array([.23,-.113,.04])
 s=solve(M,k,ang,el,1,check=True)
 x=solve([(V+offset,F)],k,ang,el,1)
 phase=np.exp(2j*k*looks(ang,el)[0]@offset).reshape(len(ang),len(el),1)
 print('translation max complex residual',abs(x[0]-s[1]*phase).max(),flush=True)
 r=solve([M[1]],k,np.arange(0,360,4),el,1)
 print('Fourier evaluation vs direct',abs(resample(r[0],360,axis=0)[ang]-s[1]).max(),flush=True)
 h=solve(M,k,ang,el,2)
 print('tightened quadrature max complex change',abs(h-s).max(),'relative',la.norm(h-s)/la.norm(h))
 for j in range(3):
  a=h[...,j];b=s[...,j];db=20*np.log10(np.maximum(abs(a),1e-16))
  use=db>db.max()-20
  print('quadrature check',j,'max dB (within 20 dB)',abs(20*np.log10(abs(a[use]/b[use]))).max())
 residuals(M[1],k)
if __name__=='__main__':control()
