"""Largest single call of the endpoint kernel (cannot be interrupted inside), and rebuilt against shipped library outputs. Argument: rebuilt library."""
import sys,time,ctypes as ct,numpy as np
from pathlib import Path
from ghost_backend.twod import polynomial_quadrature as pq
from ghost_backend.twod.operators import _get_quadrature
from ghost_backend.twod.assembly.native import construction as c,near
g=np.random.default_rng(4)
def run(n,order,k=.6-.2j):
    a=np.random.default_rng(n+order);q=a.uniform(0,6.28,n);do=np.c_[np.cos(q),np.sin(q)]*.5;ds=np.c_[np.cos(q+2),np.sin(q+2)]*.6;nn=np.ascontiguousarray(np.c_[-ds[:,1],ds[:,0]]/.6);t=time.perf_counter();r=c.shared(k,False,(True,False),*_get_quadrature(order),do,ds,nn,np.ones(n));return r,time.perf_counter()-t
q=-(g.random(400)*30*np.exp(-1j*g.random(400))/2)**2
def all_():return [run(300,o)[0] for o in(4,12,20,36,64)]+[c.recurrence(q,m,m+90) for m in(1,40,63,64,128,200)]
for o in(20,36,64):n=pq._CHUNK_SAMPLES//(2*o*o);print('order',o,'largest chunk',n,'tasks, one call %.4f s'%run(n,o)[1])
one=all_();near.library_path=lambda name:Path(sys.argv[1]).resolve()
for f in(near._dll,near._mode,c._bind):f.cache_clear()
two=all_();print('rebuilt library in use',near._dll()._name.endswith('rebuilt/near.so'),'worst relative difference to the shipped one %.1e'%max(abs(a-b).max()/abs(a).max() for a,b in zip(one,two)))
