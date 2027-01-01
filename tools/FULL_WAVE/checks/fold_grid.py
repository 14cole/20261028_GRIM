"""Look for the source of a bistatic discrepancy on a folded sheet.

The Bempp-cl route stays independent of the solver package. The two
programs see the same face orientation and the same graded strips.
"""
from argparse import ArgumentParser
import contextlib
import importlib.metadata
import sys
from time import perf_counter,process_time

import numpy as np

from .bem_shapes import shape,GHZ
from .metrics import report


def surface(n,law):
    """Parameterize the three planar parallelograms, splitting in the old direction."""
    if not 2<=n<=48 or n%2:
        raise ValueError('Use even panel counts between 2 and 48')
    a = shape('fold').reshape(3,2,3,3)
    # Indexed 0, 1, 2 then 2, 3, 0 on each original parallelogram.
    bounds = np.concatenate([a[:1,0,:1],a[:,0,1:2]],axis=0)[:,0]
    step = a[0,1,1]-bounds[0]
    np.testing.assert_allclose(bounds[1:]+step,a[:,0,2],rtol=0.,atol=1.e-15)
    np.testing.assert_allclose(bounds[:-1]+step,a[:,1,1],rtol=0.,atol=1.e-15)
    u = np.linspace(0.,1.,n+1)

    def grade(q):
        return q*(.18+.82*q)
    if law=='rim':
        x = [grade(u),u,1.-grade(1.-u)]
        v = np.where(u<=.5,.5*grade(2.*u),1.-.5*grade(2.-2.*u))
    elif law=='fold':
        v = np.where(u<=.5,.5*grade(2.*u),1.-.5*grade(2.-2.*u))
        x = [v,v,v]
    elif law=='uniform':
        v = u
        x = [u,u,u]
    else:
        raise ValueError('Unrecognized grading')
    lines = [p+q[:-1,None]*(r-p) for p,r,q in zip(bounds,bounds[1:],x)]
    edge = np.vstack(lines+[bounds[-1]])
    xyz = edge[:,None]+v[None,:,None]*step
    m = np.arange(len(edge)*(n+1)).reshape(len(edge),n+1)[:-1,:-1].ravel()
    ids = np.stack([m,m+n+1,m+n+2,m+1],axis=1)
    t = xyz.reshape(-1,3)[ids[:,[0,1,2,2,3,0]].reshape(-1,3)]
    if len(np.unique(t.reshape(-1,3),axis=0))!=(3*n+1)*(n+1):
        raise ValueError('Unmatched folded mesh')
    return t


def area(t):
    edges = np.roll(t,-1,axis=1)-t
    jac = np.linalg.norm(np.cross(edges[:,0],edges[:,1]),axis=1)
    lengths = np.linalg.norm(edges,axis=2)
    return dict(area_m2=float(jac.sum()*.5),min_m=float(lengths.min()),max_m=float(lengths.max()),
                aspect=float((lengths.max(1)**2/jac).max()))


def external():
    with contextlib.redirect_stdout(sys.stderr):
        import bempp_cl.api as api
        import numba
    from .bem_trial import run
    version = importlib.metadata.version('bempp-cl')
    assert version=='0.4.2' and numba.get_num_threads()==1
    def solve(t,order):
        with contextlib.redirect_stdout(sys.stderr):
            x,info = run(api,'fold',None,order,triangles=t)
        info.update(numba=numba.__version__,bempp=version)
        return x,info
    return solve


def internal(t,order):
    from .bem_compare import fixed
    assert order in (0,1)
    return fixed('fold',None,bool(order),1,triangles=t)


def main():
    p = ArgumentParser()
    p.add_argument('program',choices=('bem','fw'))
    p.add_argument('jobs',nargs='+',help='n/law/order')
    args = p.parse_args()
    solve = external() if args.program=='bem' else internal
    target = area(shape('fold'))['area_m2']
    for job in args.jobs:
        n,law,order = job.split('/')
        print(args.program,job,file=sys.stderr,flush=True)
        start,cpu = perf_counter(),process_time()
        n,order = int(n),int(order)
        t = surface(n,law)
        meta = area(t)
        np.testing.assert_allclose(meta['area_m2'],target,rtol=1.e-13,atol=0.)
        x,info = solve(t,order)
        assert info['unknowns']==9*n*n-4*n
        assert np.isfinite(x).all()
        report('fold_grid',start,program=args.program,job=job,ghz=GHZ,n=n,law=law,order=order,**meta,
               **info,cpu_s=process_time()-cpu,values=np.ascontiguousarray(x).view(float).tolist())


if __name__=='__main__':
    main()
