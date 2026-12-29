"""Hold out a broader passive family to test the modal correction."""
from p1 import *
rng=np.random.default_rng(380211)
err=[]
for i in range(300):
 r=rng.uniform(.2,1.49)
 t=rng.uniform(.006,min(.65*r,.18))
 e=rng.uniform(1.1,25)*(1-1j*rng.uniform(.002,.33))
 u=rng.uniform(1,2.4)*(1-1j*rng.uniform(.01,.54))
 for p in 'EH':
  m=t,e,u
  ref=width(m,r,p)
  err.append([abs(width(m,r,p,mode)-ref) for mode in ['local',curvature,symbol,both]])
a=np.array(err)
assert np.isfinite(a).all()
print(len(a),(a>3).sum(0),a.max(0),((a[:,:1]>3)&(a<=3)).sum(0),((a[:,:1]<=3)&(a>3)).sum(0))
