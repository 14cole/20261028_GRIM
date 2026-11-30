"""Measure the original float64 integrals and a compiled higher-order straight-panel candidate."""
import ctypes as ct
from functools import lru_cache
from pathlib import Path
import numpy as np
from numpy.polynomial.legendre import legvander

ROOT = Path(__file__).resolve().parent
PTR = np.ctypeslib.ndpointer(dtype='float64', flags='C_CONTIGUOUS')

@lru_cache(maxsize=1)
def compiled():
    lib = ct.CDLL(str(ROOT/'libmoments.so'))
    fn = lib.project_moments
    fn.argtypes = [ct.c_size_t, ct.c_size_t, ct.c_int, ct.c_double, *([PTR]*6)]
    fn.restype = None
    return fn

@lru_cache(maxsize=3)
def basis_coefficients(degree):
    from ghost_backend.twod.basis import abscissae
    return np.ascontiguousarray(np.linalg.inv(legvander(2*abscissae(degree)-1,degree)))

def analytic(centers, edges, lengths, k, dirs, degree):
    if degree not in (1,2,3):
        raise ValueError('Unsupported polynomial degree')
    phase_span = abs(float(k))*np.max(np.linalg.norm(edges,axis=1),initial=0.)
    if max(12,degree+3+int(np.ceil(phase_span)))>256:
        raise ValueError('Polynomial excitation needs a finer wavelength mesh.')
    arrays=[np.ascontiguousarray(x,dtype='float64') for x in (centers,edges,lengths,dirs)]
    out=np.empty((len(lengths),degree+1,len(dirs)),dtype='complex128')
    compiled()(len(lengths),len(dirs),degree,k,*arrays,basis_coefficients(degree),out.view('float64'))
    return out
