"""Isolated Linux prototype. Original formulas and multiplication order."""
import ctypes as ct
from pathlib import Path
import numpy as np
lib=ct.CDLL(str(Path(__file__).with_name('near_arithmetic.so')))
args=[ct.c_int64]*2
ptr=ct.c_void_p
lib.nodes.argtypes=args+[ptr]*6
lib.weight.argtypes=args+[ptr]*5+[ct.c_int,ptr]
lib.fixed.argtypes=args+[ptr]*5
lib.nodes.restype=lib.weight.restype=lib.fixed.restype=None

def real(value,shape):
    a=np.ascontiguousarray(value,dtype=np.float64)
    if a.shape!=shape:
        raise ValueError('invalid geometry dimensions')
    return a

def rule(origin,do,ds,normals,obs,src,x,y,w,compute_s,compute_k,obs_deriv,kernel):
    m,q=len(origin),len(x)
    frame=real(np.column_stack((origin,do,ds,normals,obs,src)),(m,10))
    x,y,w=(real(v,(q,)) for v in (x,y,w))
    distance=np.empty((m,q))
    projection=np.empty_like(distance)
    po=np.empty((m,q,2))
    lib.nodes(m,q,frame.ctypes.data,x.ctypes.data,y.ctypes.data,distance.ctypes.data,
              projection.ctypes.data,po.ctypes.data)
    green,deriv=kernel(distance)
    del distance
    weighted=np.empty((m,q,2),complex)
    def result(values,mode):
        v=np.ascontiguousarray(values,dtype=np.complex128)
        if v.shape!=(m,q):
            raise ValueError('kernel dimensions')
        lib.weight(m,q,frame.ctypes.data,y.ctypes.data,w.ctypes.data,projection.ctypes.data,
                   v.ctypes.data,mode,weighted.ctypes.data)
        return po.swapaxes(1,2) @ weighted
    s=result(green,0) if compute_s else np.zeros((m,2,2),complex)
    k=result(deriv,-1 if obs_deriv else 1) if compute_k else np.zeros((m,2,2),complex)
    return s,k

def fixed(obs,src,normals):
    m,q=obs.shape[:2]
    obs,src,n=real(obs,(m,q,2)),real(src,(m,q,2)),real(normals,(m,2))
    dist=np.empty((m,q,q))
    dot=np.empty_like(dist)
    lib.fixed(m,q,obs.ctypes.data,src.ctypes.data,n.ctypes.data,dist.ctypes.data,dot.ctypes.data)
    return dist,dot
