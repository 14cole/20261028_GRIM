"""Whole Maxwell iterations, comparing direct and diagonal translations."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time
import numpy as np
from scipy import linalg
from fullwave.assembly import fluxes,Operator,waves
from fullwave.direct import support_points
from fullwave.files import frame
from fullwave.topology import prepare_pec
from fullwave.materials import C0
from orchestration.checks.full_wave.bodies import ball_mesh
from .metrics import report,score
from .multipoles import Ball,fields
from .plane_tree import FMM,gmres,Jacobi,NearFactor,relative,neighborhood


def arrangement():
    balls = [Ball((-.45,.07,-.04),.077),Ball((-.12,-.155,.074),.083),
             Ball((.17,.15,-.081),.069),Ball((.425,-.104,.044),.074)]
    return balls,.56


def directions():
    indices = np.arange(64)
    return (13.+indices*(137.50776))%360.,(indices*43.+17.)%101.-50.


def geometry(name,level):
    if name=='balls':
        objects,ghz = arrangement()
        t = np.concatenate([ball_mesh(b.radius,level)+b.center for b in objects])
        m = prepare_pec(t)
        k = 2.e9*np.pi*ghz/C0
        op = Operator(m,fluxes(m)[0],k,share=.03,high=True)
        xyz = support_points(op)
        origins = [np.asarray(b.center) for b in objects]
        labels = np.argmin([np.linalg.norm(xyz-c,axis=1) for c in origins],axis=0)
        partition = [(np.flatnonzero(labels==i),c) for i,c in enumerate(origins)]
    elif name=='rocket':
        from .baseline import fixture
        from fullwave.solver import _preflight,_input,_model,Options
        ghz = 1.
        opt = Options(quality='survey',algorithm='dense',threads=1)
        scene = _model(*_input(fixture('rocket',ghz)[0],'m'),None,{},'.',opt,None,ghz)
        p = _preflight(scene,ghz,64,opt,None,None)
        m,op = p.mesh,p.operator
        xyz = support_points(op)
        axis = np.argmax(np.ptp(xyz,axis=0))
        labels = np.floor((xyz[:,axis]-xyz[:,axis].min())*(12.-1.e-6)/np.ptp(xyz[:,axis]))
        partition = []
        for i in np.unique(labels):
            group = np.flatnonzero(labels==i)
            origin = (xyz[group].max(0)+xyz[group].min(0))/2
            partition.append((group,origin))
    return m,op,partition,ghz


def optical(w,x,k):
    a = w.reshape(len(w),-1,2)
    b = x.reshape(len(w),-1,2)
    f = (-1j*k/(4*np.pi))*np.einsum('mli,mlj->lij',a,b)
    return f[:,[0,1,0,1],[0,1,1,0]]


def reference():
    balls,ghz = arrangement()
    start = perf_counter()
    a = fields(balls,ghz,*directions(),degree=7)
    b = fields(balls,ghz,*directions(),degree=9,extra=1)
    np.save('scratch/fmm_series.npy',b)
    report('multipole_reference',start,ghz=ghz,degree=[7,9],**score(a,b))


def run(name,level,method,order,looks,block,tol,maxiter,preconditioner):
    if not 1<=looks<=64:
        raise ValueError('Use 1 to 64 directions')
    path = Path(f'scratch/fmm_{name}_{level}.npz')
    m,op,partition,ghz = geometry(name,level)
    n = op.size
    r,p = frame(*(axis[:looks] for axis in directions()))
    rng = np.random.default_rng(11)
    probe = rng.normal(size=(n,4))+1j*rng.normal(size=(n,4))
    stats = dict(name=name,level=level,method=method,ghz=ghz,dof=n,directions=looks,
                 groups=len(partition),order=order,block=block,tol=tol,maxiter=maxiter,
                 preconditioner=preconditioner)
    cpu = process_time()
    start = perf_counter()
    b,w = waves(m,op.map,op.k0,r,p,share=op.share,threads=1)
    if method=='planes':
        fmm = FMM(m,op,partition,order)
        apply = fmm.apply
        stats.update(operator_bytes=fmm.bytes,near_entries=fmm.direct,translations=len(fmm.far),
                     kr=op.k0*fmm.radius)
    else:
        z = op.submatrix(np.arange(n),threads=1)
        apply = z.__matmul__
        stats.update(operator_bytes=z.nbytes,near_entries=n*n,translations=0)
    setup = perf_counter()
    if method=='dense':
        factor = linalg.lu_factor(z,check_finite=False)
        storage = sum(a.nbytes for a in factor)
    else:
        groups = [v[0] for v in partition]
        if preconditioner=='near':
            if method=='planes':
                near = fmm.near
            else:
                _,indices = neighborhood(op,partition)
                near = {(i,j):z[np.ix_(groups[i],groups[j])] for i,j in indices}
            pre = NearFactor(groups,near)
            stats.update(fill_blocks=pre.extra)
            del near
        else:
            diag = fmm.diagonal() if method=='planes' else [z[np.ix_(g,g)] for g in groups]
            pre = Jacobi(groups,diag)
            del diag
        storage = pre.bytes
    ready = perf_counter()
    iterations = []
    residuals = []
    if method=='dense':
        x = linalg.lu_solve(factor,b,check_finite=False)
        residuals.append(relative(apply(x)-b,b))
    else:
        x = np.empty_like(b)
        for j in range(0,b.shape[1],block):
            sl = slice(j,j+block)
            x[:,sl],steps,res = gmres(apply,pre,b[:,sl],tol,maxiter)
            iterations.append(steps)
            residuals.append(res)
    value = optical(w,x,op.k0)
    done = perf_counter()
    stats.update(cpu_s=process_time()-cpu,wall_s=done-start,assembly_s=setup-start,factor_s=ready-setup,
                 solve_s=done-ready,steps=iterations,relative_residual=max(residuals),
                 converged=bool(max(residuals)<=tol),factor_bytes=storage)
    # Score against three separate controls. Exclude these costs from the solve.
    product = apply(probe)
    if name=='balls':
        truth = np.load('scratch/fmm_series.npy')[:looks]
        stats['series'] = score(value,truth)
    if method=='dense':
        if looks==64:
            np.savez(path,field=value,product=product)
        stats['algebraic'] = score(value,value)
        stats['matrix_error'] = 0.
    else:
        with np.load(path) as ref:
            stats['algebraic'] = score(value,ref['field'][:looks])
            stats['matrix_error'] = relative(product-ref['product'],ref['product'])
    report('fmm_trial',start,**stats)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('method',choices=['dense','direct','planes','reference'])
    p.add_argument('--name',choices=['rocket','balls'],default='balls')
    p.add_argument('--level',type=int,default=2)
    p.add_argument('--order',type=int,default=8)
    p.add_argument('--block',type=int,default=8)
    p.add_argument('--looks',type=int,default=64)
    p.add_argument('--tol',type=float,default=1.e-7)
    p.add_argument('--maxiter',type=int,default=32)
    p.add_argument('--preconditioner',choices=('jacobi','near'),default='jacobi')
    args = p.parse_args()
    Path('scratch').mkdir(exist_ok=True)
    if args.method=='reference':
        reference()
    else:
        run(**vars(args))
