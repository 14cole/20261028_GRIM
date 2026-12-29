# Locate disk nulls independently by phase winding in (ka, look).
import numpy as np
from reference import K,disk,THETA
from scipy.optimize import root
hs=np.arange(.8,12.6,.1)
A=np.array([disk(h/K,8,9,140,10)[:,:178] for h in hs])
def delta(z,ax):
    return np.angle(np.take(z,range(1,z.shape[ax]),axis=ax)*np.take(z,range(z.shape[ax]-1),axis=ax).conj())
E=np.diff(delta(A,0),axis=2)-np.diff(delta(A,2),axis=0)
for i,p,j in np.argwhere(abs(E)>5):
    print(hs[i],p,j/2)
    def value(s):
        h,deg=s
        y=disk(h/K,13,14,840,14,theta=np.deg2rad(np.array([deg])))[p,0]
        return y.real,y.imag
    sol=root(value,(hs[i]+.05,j/2+.25))
    if sol.success:
        print('ka, theta, radius_m',*sol.x,sol.x[0]/K)
