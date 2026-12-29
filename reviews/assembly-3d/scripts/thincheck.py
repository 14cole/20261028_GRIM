from thin import mesh
from mom import *
k=2*np.pi*.45e9/299792458
aa=[0,13,63,90,114,153,179,227,273,329];e=[0,15,30]
g=[mesh('wing',level=0)]
a=solve(g,k,aa,e,1);b=solve(g,k,aa,e,2)
print('max absolute',abs(a-b).max(),'relative L2',la.norm(a-b)/la.norm(b))
for j in range(3):
 u=abs(b[...,j])>=abs(b[...,j]).max()*.1
 print('pol',j,'inside 20 dB max change',abs(20*np.log10(abs(a[...,j][u]/b[...,j][u]))).max())
