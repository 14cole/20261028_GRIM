"""Algebraic integration of planar boundaries versus transverse samples."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from fullwave import volume
from fullwave.topology import signed_volume,index,orient
from orchestration.checks.full_wave.bodies import box,ball_mesh
from .metrics import report


CASES = ('block','partial','simplex','shell','post','tetra')
ORDERS = [4,8,16]


def regular_box(a,b,shape):
    lengths = []
    for l,h,n in zip(a,b,shape):
        edge = np.arange(n+1.)
        lengths.append(np.diff(np.clip(edge,l,h)))
    return box(a,b),np.einsum('i,j,k->ijk',*lengths)


def simplex(a,b,shape):
    """Exact intersection with x>=a and sum((x-a)/b)<=1 by inclusion-exclusion."""
    p = np.vstack((a,a+np.diag(b)))
    faces = p[[[0,1,2],[0,1,3],[0,2,3],[1,2,3]]]
    m = index(faces)
    orient(m)
    # Extended precision where available for cancellation in the interior.
    knots = [np.maximum(0,(np.arange(n+1,dtype=np.longdouble)-x)/d)
             for n,x,d in zip(shape,a,b)]
    x,y,z = np.ix_(*knots)
    tail = np.maximum(0,1.-x-y-z)**3
    for axis in range(3):
        tail = -np.diff(tail,axis=axis)
    return m.triangles,np.asarray(tail*np.prod(b)/6.,float)


def problem(name,size):
    n = size
    shape = (n,)*3
    if name in ('block','partial'):
        a,b = ([.113,.02,.152],[.982,.849,.77]) if name=='block' else ([-.381,.313,-1.2],[1.2,.89,1.4])
        t,truth = regular_box(n*np.array(a),n*np.array(b),shape)
    elif name in ('simplex','tetra'):
        t,truth = simplex(n*np.array([.101,.064,.015]),n*np.array([.893,.79,.977]),shape)
        if name=='tetra':
            t = t[:,:,[1,2,0]]
            truth = np.transpose(truth,(1,2,0))
    elif name=='post':
        base,q = regular_box(n*np.array([0.,.25,.08]),n*np.array([1.,.75,.92]),shape)
        hole,v = regular_box(n*np.array([.38,.41,.08]),n*np.array([.62,.59,.92]),shape)
        t = np.concatenate([base,hole[:,::-1]])
        truth = q-v
    else:
        t = n*.5+ball_mesh(n*.49,4)
        truth = None
    total = signed_volume(t) if truth is None else truth.sum()
    if name!='partial':
        np.testing.assert_allclose(total,signed_volume(t),rtol=1.e-11)
    return t,shape,truth,total


def evaluate(t,shape,order,lower=None,cell=1.):
    origin = np.zeros(3) if lower is None else lower
    if order:
        from .cell_samples import fraction
        return fraction(t,shape,origin,cell,order)
    return volume.fraction(t,shape,origin,cell,4)


def run(name,order,size=48,repeat=3):
    t,shape,truth,total = problem(name,size)
    start,cpu = perf_counter(),process_time()
    times = []
    for trial in range(repeat):
        tic = perf_counter()
        f = evaluate(t,shape,order)
        times.append(perf_counter()-tic)
        if trial:
            np.testing.assert_array_equal(old,f)
        old = f
    wall,proc = perf_counter()-start,process_time()-cpu
    data = dict(size=size,name=name,order=order,repeat=repeat,triangles=len(t),volume=float(total))
    if truth is not None:
        data.update(maximum=abs(f-truth).max(),total_error=abs(f-truth).sum()/total,
                    missing=int(np.count_nonzero((truth>1.e-8)&(f<=1.e-10))))
    report('fill',start,**data,seconds_all=wall,cpu_s=proc,trials=times,
           active=int(np.count_nonzero(f>1.e-10)),relative=float((f.sum()-total)/total))


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('name',choices=CASES)
    p.add_argument('order',type=int,choices=[0]+ORDERS)
    p.add_argument('--size',type=int,default=48)
    p.add_argument('--repeat',type=int,default=3)
    run(**vars(p.parse_args()))
