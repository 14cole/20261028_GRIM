"""Prototype a correction to the response of a uniformly polarized region."""
from argparse import ArgumentParser
from time import perf_counter,process_time
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from scipy.sparse import coo_matrix

from fullwave import solve,volume
from fullwave.assembly import Operator
from fullwave.topology import signed_volume,check
from .ellipsoid import STUDY,KA,job,target,compare,report,pack
from .weak_ellipsoid import PROBES,setup


def surface(t,threads=1,cancel=None,high=False):
    """Integrate the static Hessian by two applications of the divergence theorem."""
    # div of each normalized triangle half basis is 1/area.
    # Putting the oriented vector area in one of its three halves gives
    # a uniform normal surface charge in each Cartesian direction.
    center = .5*(t.max(axis=(0,1))+t.min(axis=(0,1)))
    size = np.ptp(t.reshape(-1,3),axis=0).max()
    t = (t-center)/size
    area = .5*np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    v = signed_volume(t)
    assert v>0.
    n = len(t)
    i = np.repeat(3*np.arange(n),3)
    j = np.tile(np.arange(3),n)
    groups = np.arange(n)//64
    rows = 3*(1+groups[-1])
    indices = np.r_[j,3+j+3*np.repeat(groups,3)]
    mapping = coo_matrix((np.tile(area.ravel(),2),(np.tile(i,2),indices)),
                         shape=(3*n,rows+3)).tocsr()
    mapping.eliminate_zeros()
    k = 1.e-8
    op = Operator(SimpleNamespace(triangles=t),mapping,k,high=high)
    z = op.submatrix(3+np.arange(rows),np.arange(3),threads=threads,cancel=cancel)
    h = -z.imag.reshape(-1,3,3).sum(0)*k/v
    return .5*(h+h.T)


def discrete(f,normal,active,cancel=None):
    """Recover the volume algorithm's second-order depolarization tensor."""
    part = f[tuple(active.T)]
    b = (normal.T*(part*(1.-part)))@normal
    conv = volume.Convolution(f.shape,0.,active,False,cancel)
    for j in range(3):
        check(cancel)
        u = np.zeros((len(active),3),complex)
        u[:,j] = part
        column = conv.apply(u)
        b[:,j] -= part@column.real
    return .5*(b+b.T)/part.sum()


WEAK = [(name,n) for n in (16,32) for name in PROBES]
STATIC = [(name,n) for n in (18,30) for name in STUDY]
TRIALS = WEAK+STATIC


def run(index,high=False):
    name,n = TRIALS[index]
    if index<len(WEAK):
        y,args = setup(name,'volume',n)
    else:
        y,_ = target(name)
        args = job(name,n,KA,3,False)
    grids = []
    info = {}
    clip = volume._material_fraction
    solve_one = volume._fields
    def capture(t,*a,**kw):
        f = clip(t,*a,**kw)
        grids.append((t,f))
        return f
    def stage(fn,tag,*a,**kw):
        start,tick = perf_counter(),process_time()
        answer = fn(*a,**kw)
        info[tag+'_wall'] = perf_counter()-start
        info[tag+'_cpu'] = process_time()-tick
        return answer
    def install(points,chi,kd,d,conv,*a,**kw):
        t,f = grids.pop()
        assert not grids
        active = np.column_stack(conv.index)
        flat = np.ravel_multi_index(conv.index,f.shape)
        normals,lost = volume._fraction_normals(f,flat,active,None)
        h = stage(surface,'surface',t,high=high)
        b = stage(discrete,'volume',f,normals,active)
        info.update(normals_lost=lost,integral=h.tolist(),grid=b.tolist())
        # A constant 3-vector at every grid point times the total
        # polarization divided by the material volume. The electric
        # and magnetic sectors have the same static diagonal operator.
        update = (b-h/h.trace())/f[conv.index].sum()
        apply = conv.apply
        def corrected(u):
            out = apply(u)
            out += (u.sum(0).reshape(-1,3)@update).ravel()
            return out
        conv.apply = corrected
        return solve_one(points,chi,kd,d,conv,*a,**kw)
    start,tick = perf_counter(),process_time()
    with patch.object(volume,'_fields',install),patch.object(volume,'_material_fraction',capture):
        out = solve(**args)
    wall,cpu = perf_counter()-start,process_time()-tick
    x = out.field.reshape(-1,4)
    s = compare(x,y,False)
    s.pop('misses')
    report('mean_polarization',start,index=index,kind=name,n=n,ka=KA,high=high,
           wall=wall,cpu_s=cpu,detail=out.diagnostics[0],values=pack(x),score=s,**info)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=range(len(TRIALS)))
    p.add_argument('--high',action='store_true')
    run(**vars(p.parse_args()))
