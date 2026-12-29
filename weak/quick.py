"""Reproduce a certified level miss on an ordinary half-degree cut, in seconds."""
import numpy as np
from reference import ANGLES, disk
from run import solve
a=.1753
case=dict(family='disk',points=[[0.,0.],[a,0.]],n=0)
j=int(2*56.)
ref=np.sqrt(4*np.pi)*np.array([disk(a,*params)[1]
                 for params in [(10,12,520,13),(13,14,900,15),(16,18,1600,18)]])
y=abs(ref[-1])
g=solve(case)
v=g['ghost'][1]
print('Disk, radius 175.3 mm, 1 GHz. Certified HH, 0 to 180 degrees by 0.5 degrees.')
print('Reference dBsm at 56 degrees (three orders)',20*np.log10(abs(ref[:,j])))
print('Certified dBsm',20*np.log10(v[j]))
print('Depth dB',20*np.log10(y.max()/y[j]))
print('Signed error dB',20*np.log10(v[j]/y[j]))
print('Absolute magnitude error, percent peak',100*abs(v[j]-y[j])/y.max())
print('Maximum complex change percent',100*g['change'][1])
print('Predicted reporting depth dB',20*np.log10((1-10**(-3/20))/g['estimate'][1]))
assert max(abs(ref[:-1,j]-ref[-1,j]))<.005*y[j]
assert abs(20*np.log10(v[j]/y[j]))>3
