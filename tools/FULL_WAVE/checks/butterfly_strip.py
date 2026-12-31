"""Apply a full complementary transfer chain to long parallel PEC strips.

Retain the overlapping pair of triangles in each chosen RWG edge. Translation
in x makes their separated EFIE block Toeplitz. Verify the indexing on a
directly integrated submatrix before using that exact setup shortcut.
"""
from argparse import ArgumentParser
from time import perf_counter, process_time

import numpy as np
from scipy.linalg import toeplitz

from fullwave.assembly import Operator, fluxes
from fullwave.topology import Mesh
from .butterfly import Butterfly
from .metrics import report
from .plane_tree import relative


def kernel(n):
    step = 1./8
    offset = 2*(n+1)
    x = np.repeat(np.arange(n+1),2)*step
    y = np.tile([0.,step],n+1)
    strip = np.column_stack((x,y,np.zeros_like(x)))
    points = np.vstack((strip,strip+[0.,step*n/2,0.]))
    faces = (2*np.arange(n)[:,None,None]+np.array([[0,2,3],[0,3,1]])).reshape(-1,3)
    mesh = Mesh(points,np.vstack((faces,faces+offset)),np.zeros(4*n,int))
    a,edges = fluxes(mesh)
    ids = np.flatnonzero(edges[:,1]-edges[:,0]==3)
    ids = ids[np.argsort(edges[ids,0])]
    np.testing.assert_array_equal(edges[ids[:n],0],2*np.arange(n))
    np.testing.assert_array_equal(edges[ids[n:],0],offset+2*np.arange(n))
    op = Operator(mesh,a,2*np.pi,high=True)
    z = toeplitz(op.submatrix(ids[:n],ids[n:n+1])[:,0],
                 op.submatrix(ids[:1],ids[n:])[0])
    probe = np.unique(np.linspace(0,n-1,41).astype(int))
    sample = op.submatrix(ids[probe],ids[n+probe])
    np.testing.assert_allclose(z[np.ix_(probe,probe)],sample,rtol=1.e-9,atol=1.e-15)
    return z


def run(depth,n=2048,columns=32,count=10,tolerance=1.e-5):
    z = kernel(n)
    rng = np.random.default_rng(365)
    b = rng.normal(size=(n,columns))+1j*rng.normal(size=(n,columns))
    truth = z@b
    cpu = process_time()
    start = perf_counter()
    if depth<0:
        out = z.__matmul__
        fraction,ranks,loss = 1.,[],0.
    else:
        q = Butterfly(z,tolerance,depth)
        out = q.apply
        fraction,ranks,loss = q.ratio,q.max_rank,q.error_bound
    ready = perf_counter()
    for _ in range(count):
        y = out(b)
    end = perf_counter()
    report('butterfly_strip',start,n=n,width=n/8,depth=depth,columns=columns,
           tolerance=tolerance,products=count,setup_s=ready-start,
           apply_s=(end-ready)/count,cpu_s=process_time()-cpu,wall_s=end-start,
           operator_fraction=fraction,peak_ranks=ranks,discarded=loss,
           relative_product=relative(y-truth,truth))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('depth',type=int)
    p.add_argument('--n',type=int,default=2048)
    run(**vars(p.parse_args()))
