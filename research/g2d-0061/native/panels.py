"""Stream the regular separated near blocks in an unmodified 16 by 16 rule."""
import ctypes as ct
from collections import Counter
from pathlib import Path
from threading import Lock
import numpy as np
from ghost_backend.twod import operators as op
stock=op._integrate_linear_pairs_box_sk_batched
calls=Counter()
lock=Lock()
def library():
    try: fn=ct.CDLL(str(Path(__file__).with_name(('libpanels.dll' if __import__('os').name=='nt' else 'libpanels.so')))).panel59
    except (OSError,AttributeError): return None
    fn.argtypes=[ct.c_int,ct.c_double,ct.c_double]+[ct.c_int]*3+[ct.c_void_p]*10
    fn.restype=ct.c_int
    return fn
native=library()
def calc(k,normal_o,sg,dg,arrays):
    n=len(arrays[-1])
    if len(arrays)!=8 or not 0<n<=65536 or native is None:return None
    data=[]
    for a,shape in zip(arrays,[(16,)]*2+[(n,2)]*5+[(n,)]):
        if not isinstance(a,np.ndarray) or a.dtype!=np.float64 or a.shape!=shape:return None
        data.append(np.require(a,requirements=('C','A')))
    g=np.empty((n,2,2),np.complex128)
    d=np.empty_like(g)
    status=native(n,k.real,k.imag,int(bool(normal_o)),int(bool(sg)),int(bool(dg)),
        *(a.ctypes.data for a in [*data,g,d]))
    return None if status else (g,d)
def adapter(elements,obs_indices,src_indices,k0,obs_normal_deriv,order,
            compute_single_layer=True,compute_double_layer=True,prepared_geometry=None):
    s,d=compute_single_layer,compute_double_layer
    def fallback(reason):
        with lock:calls[reason]+=len(obs_indices)
        return stock(elements,obs_indices,src_indices,k0,obs_normal_deriv,order,s,d,prepared_geometry)
    k=complex(k0)
    if (not elements or len(elements[0].node_ids)!=2 or order!=16 or not (s or d)
        or prepared_geometry is None or not (k.real>0 and k.imag<=0)):
        return fallback('unsupported')
    a,b=(np.asarray(x,np.int64).reshape(-1) for x in [obs_indices,src_indices])
    if not 0<len(a)<=65536 or len(a)!=len(b):return fallback('size')
    p,_,seg,l,n=prepared_geometry
    t,w=op._get_quadrature(16)
    parts=(np.asarray(t),np.asarray(w),p[a],seg[a],p[b],seg[b],n[a if obs_normal_deriv else b],l[a]*l[b])
    result=calc(k,obs_normal_deriv,s,d,parts)
    if result is None:return fallback('range')
    with lock:calls['accepted']+=len(a)
    return result
def install():
    assert native is not None and op._integrate_linear_pairs_box_sk_batched is stock
    op._integrate_linear_pairs_box_sk_batched=adapter
