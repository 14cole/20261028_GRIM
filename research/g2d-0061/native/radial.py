"""Isolated P1 radial integration prototype. Keep stock graded angular exceptions."""
import ctypes as ct
from pathlib import Path
from threading import Lock
import numpy as np
from ghost_backend.twod import operators as op
F=ct.c_double
I=ct.c_int
P=ct.c_void_p
radial=ct.CDLL(str(Path(__file__).with_name(('libmoments.dll' if __import__('os').name=='nt' else 'libmoments.so')))).radial
radial.argtypes=[I,I,P,P,F,F]+[P]*9+[I]*3+[P,P]
radial.restype=I
base=op._integrate_linear_touching_pairs_sk_batched
counter=dict(calls=0,eligible=0,unchanged=0)
lock=Lock()
def stats(used,total):
    with lock:
        counter['calls']+=1
        counter['eligible']+=used
        counter['unchanged']+=total-used
def batch(pairs,shared,k0,obs_normal_deriv,order,compute_single_layer=True,
          compute_double_layer=True,table=None,geometry=None):
    k=complex(k0)
    def old():
        return base(pairs,shared,k0,obs_normal_deriv,order,compute_single_layer,
                    compute_double_layer,table=table,geometry=geometry)
    if geometry is None or not (k.real>0 and k.imag<=0 and abs(k)<1.e30) or order>64:
        return old()
    bits=np.ascontiguousarray(shared,dtype=np.bool_).reshape(-1,2)
    n=len(bits)
    if not 0<n<=1000000 or len(geometry)!=7:return old()
    geo=tuple(np.require(z,dtype=np.float64,requirements=['C','A']) for z in geometry)
    if any(x.shape!=((n,) if j in (4,5) else (n,2)) for j,x in enumerate(geo)):raise ValueError('Invalid radial input geometry')
    a,b,c,d,h,g,no=geo
    same=np.where(bits[:,0:1],a,b)==np.where(bits[:,1:],c,d)
    accept=(same.all(axis=1)&(h>0)&(g>0)&(abs(k)*(h+g)<=1.5))
    if accept.any():
        m=np.where(bits[:,:1],1.,-1.)*(b-a)
        v=np.where(bits[:,1:],1.,-1.)*(d-c)
        accept &= ~op._touching_is_acute(m,v)
    if not accept.any():
        stats(0,n)
        return old()
    t,w=op._get_quadrature(op._touching_order(order))
    t=np.require(t,dtype=np.float64,requirements=['C','A'])
    w=np.require(w,dtype=np.float64,requirements=['C','A'])
    if not (t.ndim==1 and t.shape==w.shape and 2<=len(t)<=64):return old()
    S=np.zeros((n,2,2),dtype=complex)
    K=np.zeros_like(S)
    status=radial(n,len(t),t.ctypes.data,w.ctypes.data,k.real,k.imag,
        *(a.ctypes.data for a in geo),bits.ctypes.data,accept.ctypes.data,
        bool(obs_normal_deriv),bool(compute_single_layer),bool(compute_double_layer),
        S.ctypes.data,K.ctypes.data)
    if status or not (np.isfinite(S).all() and np.isfinite(K).all()):
        stats(0,n)
        return old()
    if not accept.all():
        miss=~accept
        S[miss],K[miss]=base(None,bits[miss],k0,obs_normal_deriv,order,compute_single_layer,
                              compute_double_layer,table=table,geometry=tuple(z[miss] for z in geo))
    stats(int(accept.sum()),n)
    return S,K
def install():
    assert op._integrate_linear_touching_pairs_sk_batched is base
    op._integrate_linear_touching_pairs_sk_batched=batch
