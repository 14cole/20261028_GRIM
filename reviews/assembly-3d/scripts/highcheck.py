from controls import *
import controls
controls.k=2*np.pi*1.5e9/299792458
k=controls.k
angles=np.array([0,15,23,44,58,90,112,174,180,261,302])
elev=[0.,15.,30.]
g=[mesh('wing','near','straight',.5)]
a=solve(g,k,angles,elev,1)
h=solve(g,k,angles,elev,2)
S=np.load(Path(__file__).resolve().parents[1]/'data'/'s1500_m1_q1_wing.npz')['near_straight'][angles]
print('Fourier interpolation max abs field vs direct',abs(S-a).max(),flush=True)
print('quadrature max absolute',abs(a-h).max(),'relative L2',la.norm(a-h)/la.norm(h))
for j in range(3):
 u=abs(h[...,j])>=abs(h[...,j]).max()*.1
 print('pol',j,'inside 20 dB max change',abs(20*np.log10(abs(a[...,j][u]/h[...,j][u]))).max(),flush=True)
