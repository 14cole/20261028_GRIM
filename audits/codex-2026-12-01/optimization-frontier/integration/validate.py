import json
from pathlib import Path
import numpy as np
import mpmath as mp
from scipy.special import j0,y0,j1,y1, jn_zeros, yn_zeros
from trial import native
rng=np.random.default_rng(20261201)
z=np.unique(np.r_[np.geomspace(1e-16,4,20000),rng.uniform(0.001,4,50000),
                   [np.nextafter(x,y) for x in [.25,1.,4.] for y in [0.,x,5.]],
                   *[t[t<4] for t in (jn_zeros(0,2),jn_zeros(1,2),yn_zeros(0,3),yn_zeros(1,2))]])
z=z[z<=4]
k=237.
r=z/k
mask=k*r<=4; r=r[mask]; z=k*r
g,d=native(k,r,True)
ref=[.25*(y0(z)+1j*j0(z)), .25*k*(y1(z)+1j*j1(z))]
e=[np.max(abs(x-y)/abs(y)) for x,y in zip((g,d),ref)]
mp.mp.dps=60
z2=z[np.linspace(0,len(z)-1,41,dtype=int)]
g2,d2=native(1.,np.copy(z2),True)
refmp=[np.array([complex(.25j*mp.hankel2(n, float(q))) for q in z2]) for n in (0,1)]
em=[np.max(abs(x-y)/abs(y)) for x,y in zip((g2,d2),refmp)]
assert max(e+em)<2e-13
assert native(1.,np.array([0.,.001]),True) is None
assert native(1.,np.array([1.,4.0000001]),True) is None
print(json.dumps(dict(points=len(z),mp_points=len(z2),max_relative_scipy=e,max_relative_mpmath=em),indent=2))
