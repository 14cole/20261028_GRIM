import numpy as np
from scipy.special import spherical_jn as j,spherical_yn as y
def mie(r,f,z=0,N=55):
 k=2*np.pi*f/0.299792458
 x=k*r
 n=np.arange(1,N+1)
 p=x*j(n,x); d=j(n,x)+x*j(n,x,True)
 q=p-1j*x*y(n,x); g=d-1j*(y(n,x)+x*y(n,x,True))
 return 1j*np.sum((-1.)**n*(2*n+1)*((d-1j*z*p)/(g-1j*z*q)-(p+1j*z*d)/(q+1j*z*g)))/(2*k)
