"""Time the same two-current rows in air and in absorbing media.

The processor time records extra contention on a shared runner. Repeat in
an isolated process if using small speed differences for a decision.
"""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from fullwave.assembly import Operator
from fullwave.boundary import opaque_maps
from fullwave.topology import index
from .cache_trial import setup
from .metrics import report


def pair(ghz,count,high):
    from scipy.sparse import vstack
    base,rows = setup(ghz,count)
    mesh = index(base.t)
    if np.max(abs(mesh.triangles-base.t))>1.e-10:
        raise ValueError('Indexing changed the face order')
    j,m,_ = opaque_maps(base.map,np.ones(len(base.t)))
    basis = vstack([j,m],format='csr')
    both = np.r_[rows,rows+base.size]
    for name,eps,mu in [('air',1.,1.),('coating',2.72-.08j,1.15-.02j),
                        ('absorber',17.-.353j,3.33-1.72j)]:
        k = base.k0/abs(np.sqrt(eps*mu))
        z = np.full(len(mesh.faces),.24-.1j) if name=='air' else None
        op = Operator(mesh,basis,k,eps=eps,mu=mu,both=True,high=high,sheet=z)
        yield name,op,both


def run(ghz,count,threads,repeats,high,stages):
    for name,op,rows in pair(ghz,count,high):
        def evaluate(fast,affine):
            op.par[11],op.par[13] = fast,affine
            return op.submatrix(rows,threads=threads)
        ref = evaluate(0,0)
        for repeat in range(repeats):
            for stage in stages[::1 if repeat%2==0 else -1]:
                fast,affine = [(0,0),(1,1),(2,1),(2,2),(3,2),(4,2)][stage]
                start = perf_counter()
                tick = process_time()
                a = evaluate(fast,affine)
                cpu = process_time()-tick
                wall = perf_counter()-start
                err = a-ref
                report('dual_kernel',start,mesh_ghz=ghz,kind=name,wave_number=op.par[1:3].tolist(),
                       dof=op.size,rows=len(rows),repeat=repeat,high=high,stage=stage,
                       supported=op.native.fw_lanes(),
                       native_threads=threads,assembly_s=wall,process_s=cpu,
                       relative_peak=float(abs(err).max()/abs(ref).max()),
                       relative_frobenius=float(np.linalg.norm(err)/np.linalg.norm(ref)))
                del a,err


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=1.5)
    p.add_argument('--count',type=int,default=48)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--repeats',type=int,default=3)
    p.add_argument('--high',action='store_true')
    p.add_argument('--stages',type=int,nargs='+',default=[1,2,3])
    run(**vars(p.parse_args()))
