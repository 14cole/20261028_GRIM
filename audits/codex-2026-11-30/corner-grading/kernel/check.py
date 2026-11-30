"""Reference S/K blocks on literal IEEE endpoints, independent of GHOST quadrature estimates."""
import argparse,json,sys
from pathlib import Path
from types import SimpleNamespace
import mpmath as mp
import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.special import hankel2
p=argparse.ArgumentParser();p.add_argument('checkout',type=Path);p.add_argument('out',type=Path)
p.add_argument('--python',action='store_true');a=p.parse_args()
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.twod import operators as op
from ghost_backend.twod.assembly.native import near
if a.python:
    near.box_arguments=lambda *args,**kwargs:None
mp.mp.dps=68
k=2*np.pi*2.5e9/299792458
raw=np.array([[-.037,-.031],[-.036342525,-.030891625],[-.03568505,-.03078325],[-.029265,-.029725]])
def elem(x,y,i):
    v=y-x;L=np.linalg.norm(v);t=v/L
    return SimpleNamespace(p0=x,p1=y,length=L,tangent=t,normal=np.array([-t[1],t[0]]),center=(x+y)/2,panel_index=i)
def reference(pts,obs_deriv,q):
    points=tuple(tuple(mp.mpf(float(c)) for c in v) for v in pts)
    def delta(x,y):return [x[i]-y[i] for i in range(2)]
    def norm(v):return mp.sqrt(sum(c*c for c in v))
    def dot(a,b):return sum(x*y for x,y in zip(a,b))
    o0,o1,s0,s1=points
    od=delta(o1,o0); sd=delta(s1,s0); disp=delta(o0,s0)
    v=od if obs_deriv else sd
    normal=[-v[1]/norm(v),v[0]/norm(v)]
    # Project the exact endpoint differences before converting to working precision.
    # The tangent term for the panel defining the normal is analytically zero.
    h0,ho,hs=map(float,[dot(disp,normal),dot(od,normal),dot(sd,normal)])
    nodes,w=leggauss(q);nodes=(nodes+1)/2;w=w/2
    x=nodes[:,None];y=nodes[None,:]
    dx=np.asarray(disp,dtype=float)+x[:,:,None]*np.asarray(od,dtype=float)-y[:,:,None]*np.asarray(sd,dtype=float)
    r=np.linalg.norm(dx,axis=2)
    proj=(h0+x*ho-y*hs)/r
    s=.25j*hankel2(0,k*r)
    deriv=(-.25j if obs_deriv else .25j)*k*hankel2(1,k*r)*proj
    # Check both special-function branches against independent arbitrary precision.
    for v in (float(r[0,0]),float(r[q//2,-1]),float(r[-1,q//2])):
        for n in (0,1):
            bas=complex(mp.hankel2(n,mp.mpf(float(k))*mp.mpf(v)))
            assert abs(hankel2(n,k*v)-bas)<3e-14*max(abs(bas),1.)
    phi=w[:,None]*np.column_stack((1-nodes,nodes))
    area=float(norm(od)*norm(sd))
    return [area*phi.T@u@phi for u in (s,deriv)]
def score(v,b):
    return float(np.linalg.norm(v-b))
offset=raw.copy();offset[2:,1]+=4e-8
bend=raw.copy();bend[3,1]+=2e-6
exact=np.array([[.03125,.03125],[.03125+2**-11,.03125+2**-12],[.03125+2**-10,.03125+2**-11],[.03125+2**-8,.03125+2**-9]])
cases={'captured':raw,'physical_offset':offset,'physical_bend':bend,'exact_dyadic':exact,'translated':raw+np.array([1234.,-1234.])}
a.out.mkdir(exist_ok=True,parents=True);rows=[];arrays={}
for name,ends in cases.items():
    o=elem(*ends[:2],0);s=elem(*ends[2:],2)
    for deriv in (False,True):
        R=reference(ends,deriv,72); low=reference(ends,deriv,44)
        tag=f'{name}_{int(deriv)}'
        for label,block in zip(('S','K'),R):arrays[tag+'_truth_'+label]=block
        rec=dict(case=name,observer_derivative=deriv,reference_S_norm=float(np.linalg.norm(R[0])),reference_K_norm=float(np.linalg.norm(R[1])),reference_order_difference=[score(i,j) for i,j in zip(R,low)])
        try:
            S,K=op._integrate_linear_pairs_adaptive_sk_batched([o],[s],k,deriv,16,max_depth=2)
            for label,block in zip(('S','K'),(S[0],K[0])):arrays[tag+'_'+label]=block
            rec.update(outcome='completed',absolute_errors=[score(S[0],R[0]),score(K[0],R[1])])
        except FloatingPointError as exc:rec.update(outcome='exceeded two validation refinements',message=str(exc))
        rows.append(rec)
np.savez_compressed(a.out/'blocks.npz',**arrays)
(a.out/'scores.json').write_text(json.dumps(rows,indent=2)+'\n')
