"""Convergence of double-cube scalar moments used by the pulse comparison."""
from argparse import ArgumentParser
from itertools import combinations_with_replacement
from time import perf_counter,process_time

import numpy as np

from .galerkin import exact,moments,product_kernel
from .metrics import report


def run(kd):
    start,cpu = perf_counter(),process_time()
    x = np.array(list(combinations_with_replacement(range(8),3)),float)
    near = x[:,2]<=3.
    a,b = exact(x,kd,16)
    checks = []
    for order in [4,6,8,10,12]:
        t = process_time()
        s,g,h = moments(x,kd,order)
        d = h+np.eye(3)*(kd**2*s)[:,None,None]
        e = -1j*kd*g
        # The integrated Helmholtz equation has a unit self delta.
        trace = d.trace(axis1=1,axis2=2)-2*kd*kd*s
        trace[0] += 1.
        checks.append(dict(order=order,cpu_s=process_time()-t,
                           trace=float(abs(trace).max()),dyad=float(abs(d-a).max()),
                           curl=float(abs(e-b).max()),axis=float(abs(g[x==0.]).max())))
    methods = {}
    for kind in ('center','scaled','radiation','cell'):
        d,e = product_kernel(x,kd,kind)
        def errors(use):
            return dict(dyad=float(abs((d-a)[use]).max()),curl=float(abs((e-b)[use]).max()),
                        imaginary=float(abs((d-a).imag[use]).max()),
                        real_curl=float(abs((e-b).real[use]).max()))
        methods[kind] = dict(near=errors(near),far=errors(~near))
    report('pulse_integral',start,kd=kd,reference=16,offsets=len(x),near=int(near.sum()),
           checks=checks,methods=methods,cpu_s=process_time()-cpu)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kd',type=float)
    run(**vars(p.parse_args()))
