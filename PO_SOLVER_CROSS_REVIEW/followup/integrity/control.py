"""Independent physical covariance controls. No basis rotation option is exposed to the user."""
from experiments import *
from intrinsic import candidate,topology,prepare,valid
from diagonal import diagonals

def test(k):
 t,a,e,f=get(k)
 U=frame(a,e)
 base=candidate(t)
 print(k,'area',valid(t).sum()/2,'frames',len(base[2]),'weighted centroid',base[1],flush=True)
 print('canonical area delta',valid(base[0]).sum()/2-valid(t).sum()/2,flush=True)
 # Deliberate non-applicability and safety controls.
 try:candidate(t[:-1]);raise AssertionError
 except ValueError as err:print('one face missing',err)
 q=t.copy()
 q=(q/np.max(abs(q)))*0.1
 box=np.array([[-1,-1,-1],[-1,-1,1],[-1,1,-1],[-1,1,1],[1,-1,-1],[1,-1,1],[1,1,-1],[1,1,1]],float)
 from scipy.spatial import ConvexHull
 try:candidate(box[ConvexHull(box).simplices]);raise AssertionError
 except ValueError as err:print('cube',err)
 # Negative-control geometry changes should survive.
 pts=base[0].reshape(-1,3)
 u=np.unique(t.reshape(-1,3),axis=0)
 point=u[np.argmax(u[:,1])]
 q=t.copy()
 q[np.all(t==point,axis=2)]+=np.array([0,.0001,0])
 assert not np.array_equal(base[0],candidate(q)[0])
 print('0.1 mm perturbation retained')
 # Independently rotate mesh and look basis, sampled centering and axis policy stress.
 rng=np.random.default_rng(724)
 p0,D0,B0,c0,n=prepare(t,U)
 for j in range(8):
  R=rot(rng.normal(size=3),rng.uniform(0,360));delta=rng.uniform(-5,5,3)
  mesh=t[rng.permutation(len(t))]@R+delta
  p,D,B,c,n=prepare(mesh,U@R)
  print('stencil',j,'equal triangles',np.array_equal(p0,p),'max D,B,c',abs(D0-D).max(),abs(B0-B).max(),abs(c-(c0@R+delta)).max(),flush=True)
for k in ['rocket','four','fore','wing']:test(k)
