"""Estimate the static depolarization correction without three vector FFTs."""
from argparse import ArgumentParser
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np
from scipy.fft import rfftn,irfftn,next_fast_len

from fullwave import volume
from fullwave.topology import check
from . import mean_polarization
from .depolarization_probe import accelerated


def correlate(f,normal,active,cancel=None):
    """Use the autocorrelation of the clipped indicator as a pair count."""
    check(cancel)
    part = f[tuple(active.T)]
    b = (normal.T*(part*(1.-part)))@normal
    shape = tuple(next_fast_len(2*n-1) for n in f.shape)
    # tiny fractions outside the set of unknowns have no polarization
    g = rfftn(np.where(f>1.e-10,f,0.),s=shape)
    check(cancel)
    g[:] = g.real*g.real+g.imag*g.imag
    c = irfftn(g,s=shape,overwrite_x=True)
    del g
    check(cancel)
    # The dyad is even under full inversion. Retain x>=0 and
    # count a second copy of every strictly positive x plane.
    nx,ny,nz = f.shape
    y = np.arange(1-ny,ny)
    z = np.arange(1-nz,nz)
    r2 = y[:,None].astype(float)**2+z.astype(float)**2
    near = (abs(y[:,None])<=3)&(abs(z)<=3)
    for i in range(nx):
        check(cancel)
        plane = c[i][np.ix_(y,z)]
        if i>0:
            plane *= 2.
        rr = r2+i*i
        if i<=3:
            a,u = np.nonzero(near)
            offsets = np.column_stack([np.full(len(a),i),y[a],z[u]])
            b -= np.einsum('nij,n->ij',volume._static(offsets),plane[near])
            plane[near] = 0.
            rr[near] = 1.
        w = plane/(rr*rr*np.sqrt(rr)*(4*np.pi))
        trace = float(np.sum(w*rr))
        sy,sz = np.sum(w,axis=1),np.sum(w,axis=0)
        b[0,0] += trace-3*i*i*sy.sum()
        b[1,1] += trace-3*(sy@(y*y))
        b[2,2] += trace-3*(sz@(z*z))
        b[0,1] -= 3*i*(sy@y)
        b[0,2] -= 3*i*(sz@z)
        b[1,2] -= 3*np.einsum('i,ij,j->',y,w,z)
    return (np.triu(b)+np.triu(b,1).T)/part.sum()


def run(index,level):
    base = mean_polarization.report
    def record(label,start,**info):
        base('mean_fast',start,level=level,**info)
    def surface(*a,**kw):
        return accelerated(*a,level=level,**kw)
    with patch.multiple(mean_polarization,discrete=correlate,surface=surface,report=record):
        mean_polarization.run(index)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=range(len(mean_polarization.TRIALS)))
    p.add_argument('--level',type=int,choices=range(4),default=1)
    run(**vars(p.parse_args()))
