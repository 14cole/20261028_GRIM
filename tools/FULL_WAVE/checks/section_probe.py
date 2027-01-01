"""Compare exact area, normal second moment and integrated derivative."""
from argparse import ArgumentParser
import ctypes as ct
from pathlib import Path
from unittest.mock import patch

import numpy as np

from . import interface_probe as trial


METHODS = ('area','moment')


def section(t,shape,indices):
    library = ct.CDLL(str(Path('scratch/section.so').resolve()))
    f = library.fw_section
    integer,pointer = ct.c_int,ct.c_void_p
    f.argtypes = [integer,pointer,integer,integer,integer,pointer,integer,pointer]
    f.restype = integer
    t = np.ascontiguousarray(t,dtype=np.float64)
    assert t.shape==(len(t),3,3)
    labels = np.full(shape,-1,dtype=np.int32)
    labels[indices] = np.arange(len(indices[0]))
    out = np.zeros((len(indices[0]),9))
    if len(out) and f(len(t),t.ctypes.data,*shape,labels.ctypes.data,len(out),out.ctypes.data):
        raise ValueError('Section quadrature failed')
    return out


def proposal(method,t,points,shape,cell,lower,skin,f,cancel):
    ids = tuple(np.rint((points-lower)/cell-.5).astype(int).T)
    selected = f[ids]<1.-1.e-12
    cuts = tuple(v[selected] for v in ids)
    a = section((skin-lower)/cell,shape,cuts)
    n = np.zeros_like(points)
    if method=='area':
        vector = a[:,:3]
        d = np.linalg.norm(vector,axis=1)
        active = d>1.e-7
        n[selected.nonzero()[0][active]] = vector[active]/d[active,None]
    elif method=='moment':
        c = a[:,[3,8,7,8,4,6,7,6,5]].reshape(-1,3,3)
        val,basis = np.linalg.eigh(c)
        active = val[:,2]-val[:,1] > 1.e-9*np.maximum(val[:,2],1.e-14)
        n[selected.nonzero()[0][active]] = basis[active,:,2]
    else:
        raise ValueError(method)
    return n


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=range(len(trial.TRIALS)))
    i = p.parse_args().index
    with patch.object(trial,'proposal',proposal):
        for method in METHODS:
            trial.run(i,method)
