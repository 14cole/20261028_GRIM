"""Bound adaptive work and verify S/K for a separated slanted pair with tiny real flux.

Use: python regression.py /path/to/checkout output.json
"""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.special import hankel2

p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.twod import operators as op
from ghost_backend.twod.assembly.native import near
source=json.loads((Path(__file__).parent/'pair-fixture.json').read_text())
ends=np.array(source['endpoints'])
k=2*np.pi*2.5e9/299792458.

def element(start,end,normal):
    d=end-start;length=np.linalg.norm(d);t=d/length
    return SimpleNamespace(p0=start,p1=end,center=(start+end)/2,normal=np.array(normal),length=length,tangent=t)

def reference(obs,src,which):
    # Form the perpendicular projection with long-double coordinates before
    # passing the real radii to SciPy (long double offers extra bits on x86 Linux).
    x,w=leggauss(64);x=x/2+.5;w=w/2
    T=x.astype(np.longdouble)
    o=obs.p0.astype(np.longdouble);s=src.p0.astype(np.longdouble)
    od=obs.p1.astype(np.longdouble)-o;sd=src.p1.astype(np.longdouble)-s
    dx=(o-s)[None,None,:]+T[:,None,None]*od[None,None,:]-T[None,:,None]*sd[None,None,:]
    nbase=od if which else sd
    normal=np.array([-nbase[1],nbase[0]])/np.linalg.norm(nbase)
    if float(normal @ (obs.normal if which else src.normal))<0:normal=-normal
    proj=np.sum(dx*normal,axis=-1)
    r=np.asarray(np.linalg.norm(dx,axis=-1),float)
    h0=.25j*hankel2(0,k*r)
    h1=(-.25j if which else .25j)*k*hankel2(1,k*r)*np.asarray(proj,float)/r
    V=np.column_stack((1-x,x))*w[:,None]
    return tuple(obs.length*src.length*(V.T@v@V) for v in (h0,h1))

def record(mode,which,obs,src):
    ref=reference(obs,src,which)
    base_boxes=op._integrate_linear_boxes_sk
    orig_scalar=op._integrate_linear_pair_box_sk_vectorized
    count=0
    native_calls=0
    native_blocks=near.box_blocks
    def track_native(*args,**kwargs):
        nonlocal native_calls
        native_calls+=1
        return native_blocks(*args,**kwargs)
    def add(rows):
        nonlocal count
        count+=rows
        if count>325:raise RuntimeError('more than 325 quadrature boxes for a smooth separated pair')
    def track(*args,**kwargs):
        add(len(args[1]));return base_boxes(*args,**kwargs)
    def scalar(*args,**kwargs):
        add(1);return orig_scalar(*args,**kwargs)
    try:
        if mode=='scalar':
            with patch.object(op,'_integrate_linear_pair_box_sk_vectorized',scalar):
                actual=op._integrate_linear_pair_adaptive_sk(obs,src,k,which,16,15)
        else:
            with patch.object(op,'_integrate_linear_boxes_sk',track):
                if mode=='python':
                    with patch.object(near,'box_arguments',return_value=None):
                        val=op._integrate_linear_pairs_adaptive_sk_batched([obs],[src],k,which,16)
                else:
                    with patch.object(near,'box_blocks',track_native):
                        val=op._integrate_linear_pairs_adaptive_sk_batched([obs],[src],k,which,16)
                    assert native_calls>0, 'distributed native near kernel did not execute'
            actual=tuple(v[0] for v in val)
        errs=[float(np.max(abs(v-r))) for v,r in zip(actual,ref)]
        assert errs[0]<2e-17 and errs[1]<2e-17
        return dict(result='passed',boxes=count,native_calls=native_calls,abs_errors=errs,ref_K_norm=float(np.linalg.norm(ref[1])))
    except (RuntimeError,AssertionError) as e:return dict(result='failed',boxes=count,native_calls=native_calls,reason=str(e))
    
rows=[]
for offset in [0.,2.e-10,1.8e-4]:
    o=element(*ends[:2],source['on'])
    shift=np.array(source['on'])*offset
    s=element(ends[2]+shift,ends[3]+shift,source['sn'])
    for deriv in [True,False]:
        for mode in ['native','python','scalar']:
            rows.append(dict(offset=offset,derivative_on_observer=deriv,mode=mode,**record(mode,deriv,o,s)))
a.output.write_text(json.dumps(rows,indent=2)+'\n')
failed=[r for r in rows if r['result']!='passed']
print(len(rows)-len(failed),'passed,',len(failed),'failed')
sys.exit(bool(failed))
