"""Research-only alternate evaluator. Keep the actual adaptive splitting and tests."""
from pathlib import Path
import ctypes as c
import numpy as np
from ghost_backend.twod import operators as op
stock=op._integrate_linear_pair_box_sk_vectorized
def loader():
    try:fn=c.CDLL(str(Path(__file__).resolve().with_name('libinterval.so'))).interval72
    except (OSError,AttributeError):return None
    fn.argtypes=[c.c_int]*5+[c.c_void_p]*6
    fn.restype=c.c_int
    return fn
native=loader()
def block(obs_elem,src_elem,k0,obs_normal_deriv,obs_interval,src_interval,obs_order,src_order,
          compute_single_layer=True,compute_double_layer=True,geometry=None):
    def regular():
        return stock(obs_elem,src_elem,k0,obs_normal_deriv,obs_interval,src_interval,obs_order,src_order,
                     compute_single_layer,compute_double_layer,geometry)
    a,b=int(obs_order),int(src_order)
    if native is None or min(a,b)<2 or max(a,b)>64 or not (compute_single_layer or compute_double_layer):
        return regular()
    if geometry is None:
        p,u=obs_elem.p0,obs_elem.p1-obs_elem.p0
        q,v=src_elem.p0,src_elem.p1-src_elem.p0
        n=(obs_elem if obs_normal_deriv else src_elem).normal
    else:p,u,_,q,v,_,n=geometry
    k=complex(k0)
    g=np.asarray([k.real,k.imag,*obs_interval,*src_interval,obs_elem.length,src_elem.length,*p,*u,*q,*v,*n],dtype=np.float64)
    rules=(*op._get_quadrature(a),*op._get_quadrature(b))
    if g.shape!=(18,) or any(not(isinstance(r,np.ndarray) and r.shape==(m,) and r.dtype==np.float64
                and r.flags.c_contiguous and r.flags.aligned)for m,r in zip((a,a,b,b),rules)):return regular()
    out=np.empty((2,2,2),complex)
    code=native(a,b,bool(obs_normal_deriv),bool(compute_single_layer),bool(compute_double_layer),g.ctypes.data,
                *(x.ctypes.data for x in rules),out.ctypes.data)
    if code:return regular()
    return out[0],out[1]
def install():
    assert op._integrate_linear_pair_box_sk_vectorized is stock and native is not None
    op._integrate_linear_pair_box_sk_vectorized=block
