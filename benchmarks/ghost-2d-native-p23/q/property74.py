"""Deterministic local consistency checks, separate from full solver acceptance."""
from types import SimpleNamespace as NS
from unittest.mock import patch
from itertools import product
from pathlib import Path
import sys,json
import numpy as np
sys.path.insert(0,'rc')
from ghost_backend.twod.assembly.native import construction as c
from ghost_backend.twod import polynomial_quadrature as pq, operators as op
from ghost_backend.compressed import nested

rng=np.random.default_rng(740012)
def elem(theta,radius,first,degree):
    v=radius*np.array([np.cos(theta),np.sin(theta)])
    a,b=(np.zeros(2),v) if first else (v,np.zeros(2))
    dx,dy=b-a
    return NS(p0=a,p1=b,node_ids=tuple(range(degree+1)),panel_index=1,
              normal=np.array([-dy,dx])/radius,length=radius)
def rel(a,b):
    return np.max(abs(a-b))/np.max(abs(b))
summary={'angle_pairs':0,'monomial':0.,'nodal':0.,'recurrence':0.,'contraction':0.,'wave_batches':0}
for order,first,second,obs,scale,loss in product((20,36),(0,1),(0,1),(0,1),(1.e-5,1.,100.),(0.,.024,1.3)):
    k=(1.999/scale)*np.exp(-1j*loss)
    pairs=[]
    for p in range(8):
        angle=rng.uniform(-np.pi,np.pi)
        left=elem(angle,scale*rng.uniform(.05,.6),first,2+p%2)
        right=elem(angle+rng.uniform(1.7,3.1),scale*rng.uniform(.01,.4),second,2+(p//2)%2)
        pairs.append((left,right))
    g=pq._PairGeometry(pairs)
    args=(None,None,k,obs,order,'shared',(first,second),None,g,np.arange(len(pairs)),np.tile([0.,1.,0.,1.],(len(pairs),1)))
    with patch.object(c,'shared',wraps=c.shared) as call:
        y=pq._evaluate_chunk(*args)
        call.assert_called_once()
        assert c.shared(*call.call_args.args) is not None
    with patch.object(c,'shared',return_value=None):
        r=pq._evaluate_chunk(*args)
    for i,(a,b) in enumerate(pairs):
        summary['angle_pairs']+=1
        for key,candidate,ref in [('monomial',y[i],r[i]),('nodal',pq._project(y[i],a,b),pq._project(r[i],a,b))]:
            for x,z in zip(candidate,ref):
                summary[key]=max(summary[key],float(rel(x,z)))
for m,n in product([2,8,31,43,64,69,77,110,191],[8,16,40,96,512]):
    z=rng.uniform(.01,.99,n)*np.exp(2j*np.pi*rng.random(n))
    for k in [.02+0j,3.12-2.1j,31.-.002j]:
        x=k*abs(z)
        with patch.object(c,'recurrence',return_value=None):
            r=nested.regular(x,m)
        got=nested.regular(x,m)
        summary['recurrence']=max(summary['recurrence'],float(rel(got,r)))
        powers=np.empty_like(got);powers[0]=1
        for i in range(1,m+1):np.multiply(powers[i-1],z,out=powers[i])
        ix=rng.integers(n//8,size=n//4,dtype=np.int64)
        w=rng.normal(size=(len(ix),8))
        for u,y in zip((powers,powers.conj()),c.moments(z,got,ix,w,m+1)):
            ref=np.einsum('oeg,eg->eo',(u*r).reshape(m+1,-1,8)[:,ix],w)
            summary['contraction']=max(summary['contraction'],float(rel(y,ref)))
        summary['wave_batches']+=1
print(json.dumps(summary))
assert summary['recurrence']<1e-13 and summary['contraction']<1e-13
assert summary['monomial']<1e-11 and summary['nodal']<1e-10
