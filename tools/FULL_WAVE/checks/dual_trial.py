"""Low-frequency transmission. Separate charge breakdown from curl leakage."""
from argparse import ArgumentParser
from copy import copy
from time import perf_counter, process_time

import numpy as np
from scipy.linalg import get_lapack_funcs, lu_factor, lu_solve
from scipy.sparse import block_diag

from fullwave.assembly import Operator, fluxes, waves
from fullwave.boundary import opaque_maps
from fullwave.direct import contract
from fullwave.files import frame
from fullwave.loop_tree import cycles, transform, projection
from fullwave.topology import prepare_pec, norm

from .long_wave import R, CENTER, ball_mesh, directions, compare, report, pack, truth, PROFILES
from .loop_trial import SCALES


METHODS = ('ordinary','charge','drop','static','rescale')


def calculate(ops, rows, cols=None, balanced=None, ratio=1.):
    def integrate(op):
        t = copy(op)
        t.par = op.par.copy()
        if balanced is not None:
            t.par[0] = balanced
        t.par[1:3] *= ratio
        return t.submatrix(rows,cols,threads=1)
    return sum(integrate(op) for op in ops)


def sample(method, mesh, ka, sub, incident, coords, y):
    start, cpu = perf_counter(), process_time()
    k = ka/R
    profile = PROFILES['constant']
    eps, mu = profile.eps[0], profile.mu[0]
    j, _ = fluxes(mesh)
    m = j.shape[1]
    e, hmap, _ = opaque_maps(j,np.ones(len(mesh.faces)))
    total = block_diag([j,j],format='csr')
    ops = [Operator(mesh,total,k,both=True),
           Operator(mesh,total,k,eps=eps,mu=mu,both=True)]
    ids = np.arange(2*m)
    note = {}
    if method == 'ordinary':
        scale = 1.
        z = calculate(ops,ids)
        b = waves(mesh,e,k,*incident,magnetic=hmap,threads=1)[0]
        w = waves(mesh,e,k,*coords,magnetic=hmap,threads=1)[1]
    else:
        loops, tree = cycles(j)
        n = loops.shape[1]
        t = mesh.triangles
        h = float(np.sqrt(norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).mean()))
        scale = k*h
        s = calculate(ops,ids,balanced=1./h)
        z = np.empty_like(s)
        for part in (slice(None,m),slice(m,None)):
            block = ids[part]
            v = (2*calculate(ops,block,block,2./h)-s[part,part])/3
            z[part,part] = transform(v,s[part,part]-v,loops,tree,scale,None)
        cross = .5*(s[:m,m:]+s[m:,:m].T)
        pair = z[:m,m:]
        pair[:n,n:] = loops.T @ cross[:,tree]
        pair[n:,:n] = (loops.T @ cross[tree].T).T
        pair[n:,n:] = scale * cross[np.ix_(tree,tree)]
        ratio = 1.
        if method == 'drop':
            pair[:n,:n] = 0.
        else:
            if method in ('static','rescale'):
                def curl(q):
                    # For one interface the two off-diagonal blocks
                    # have the same entries before symmetrization.
                    a = calculate(ops,ids[:m],ids[m:],1./h,q)
                    return .5*(a+a.T)
                ratio = 1. if method=='static' else max(1.,1.e-4/(k*mesh.size))
                cross = ((curl(ratio) if ratio!=1 else cross)-curl(0.))/ratio**2
            pair[:n,:n] = (loops.T @ (loops.T @ cross).T).T/scale
        z[m:,:m] = pair.T
        note = dict(kh=scale,ratio=ratio,loops=n,curl_max=float(abs(pair[:n,:n]).max()))

        def wave(d,p):
            def project(basis):
                return projection(mesh,j,k,d,basis,loops,tree,h,None)
            return np.vstack([project(p),-project(np.cross(p,d[:,None]))])
        b,w = wave(*incident), wave(*coords)
    lu, piv = lu_factor(z,check_finite=False)
    x = lu_solve((lu,piv),b,check_finite=False)
    f = contract(w,x,False)*(-1j*k*scale/(4*np.pi))
    f = f[:,[0,1,0,1],[0,1,1,0]]
    wall, ticks = perf_counter()-start, process_time()-cpu
    rcond, status = get_lapack_funcs('gecon',(lu,))(lu,np.linalg.norm(z,1))
    assert status==0
    residual = np.linalg.norm(z@x-b,axis=0)/np.linalg.norm(b,axis=0)
    stats = compare(f,y,False)
    del stats['misses']
    report('dual_trial',start,method=method,ka=ka,dof=2*m,sub=sub,wall=wall,cpu_s=ticks,
           residual=float(residual.max()),rcond=float(rcond),score=stats,**note,
           truth=pack(y),values=pack(f))


def run(sub,scales,methods):
    mesh = prepare_pec(ball_mesh(R,sub)+CENTER)
    az,el,tx = directions(False)
    coords = frame(np.repeat(az,len(el)),np.tile(el,len(az)))
    incident = frame(*tx)
    for i,x in enumerate(scales):
        y = truth('dielectric',x)
        j = i%len(methods)
        for method in methods[j:]+methods[:j]:
            sample(method,mesh,x,sub,incident,coords,y)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('sub',type=int,choices=(1,2,3))
    p.add_argument('--scales',nargs='+',type=float,default=SCALES)
    p.add_argument('--methods',nargs='+',choices=METHODS,default=METHODS)
    run(**vars(p.parse_args()))
