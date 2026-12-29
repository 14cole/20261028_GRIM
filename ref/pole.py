"""At PEC, Z/eta0=j*tan(k*d*s*sqrt(a))/sqrt(a) for epsilon=a, mu=1."""
import json,numpy as np
f=9.37
d=.88*.299792458/(4*f)
x=1/(.88*np.sqrt(1.1))
assert .88*1.1<1<.88*1.1**1.5
def imag(t):return 376.730313668*np.tan(np.pi/2*.88*t*np.sqrt(1.1))/np.sqrt(1.1)
json.dump(dict(f=f,d=d,s=x,eps=1.1,delta=.0001,left=imag(x-.0001),right=imag(x+.0001),expected='No finite reactance bounds or sidecar. Interior pole under simultaneous +10% permittivity and varying thickness ±10%.'),open('cases/pole.json','w'))
