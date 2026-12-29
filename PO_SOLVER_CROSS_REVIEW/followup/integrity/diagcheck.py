from experiments import *
from intrinsic import prepare
for k in ['rocket','four','fore','wing']:
 t,a,e,f=get(k)
 for case in ['original','diagonal']:
  q,U,d,R=variant(t,a,e,case)
  pts,D,B,c,n=prepare(q,U,"planar")
  if case=='original':p0,D0,B0,c0=pts,D,B,c
  print(k,case,n,len(pts),np.array_equal(p0,pts),np.max(abs(D-D0)),np.max(abs(B-B0)),np.max(abs(c-(c0@R+d))))
