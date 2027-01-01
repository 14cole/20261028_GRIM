"""Stationarity of a monostatic sector reaction under inexact factorization."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time
from unittest.mock import patch
import sys

import numpy as np

from fullwave import reciprocal
from fullwave.blocked import product
from fullwave.direct import Stats
from .tree_data import load, nodes, audit
from .metrics import report, score, peak_mib


def drop(h,tolerance):
    """Use only the leading strip directions when building a preconditioner.

    This is a heuristic on row energy. A later residual uses *all* original
    coefficients. No bound on the accuracy of a truncated current is assumed.
    """
    budget = h.cfg.budget
    h.cfg.tolerance = tolerance
    before = budget.bytes
    inputs = retained = 0
    for _,node in nodes(h.root):
        if node.children is None:
            continue
        for p in node.upper:
            if p.q is None:
                continue
            budget.add(-p.bytes)
            n = len(p.v)
            inputs += n
            energy = np.einsum('ij,ij->i',p.v.real,p.v.real,dtype=float)
            energy += np.einsum('ij,ij->i',p.v.imag,p.v.imag,dtype=float)
            tail = np.cumsum(energy[::-1])
            lose = min(n-1,int(np.searchsorted(tail,tail[-1]*(tolerance*.5)**2)))
            if lose:
                p.q = np.asfortranarray(p.q[:,:-lose])
                p.v = p.v[:-lose].copy(order='C')
            budget.add(p.bytes)
            retained += len(p.v)
    return dict(full_bytes=before,reduced_bytes=budget.bytes,
                input_columns=inputs,kept_columns=retained)


def action(h,x,single):
    """Apply the complete assembled sector with the common BLAS worker pool."""
    dtype = np.complex64 if single else np.complex128
    x = np.array(x,order='F',dtype=dtype,copy=True)
    y = np.zeros_like(x)
    for _,node in nodes(h.root):
        if node.children is None:
            row = slice(node.lo,node.hi)
            y[row] += product(np.asarray(node.diag,dtype),x[row])
            continue
        first = node.lo
        col = slice(node.mid,node.hi)
        for p in node.upper:
            row = slice(first, first+p.n)
            first += p.n
            v = np.asarray(p.v,dtype)
            if p.q is None:
                y[row] += product(v,x[col])
                y[col] += product(v.T,x[row])
            else:
                q = np.asarray(p.q,dtype)
                y[row] += product(q,product(v,x[col]))
                y[col] += product(v.T,product(q.T,x[row]))
    return np.asarray(y,complex)


def inner(x,y):
    return np.einsum('ij,ij->j',x,y)


def run(path,tolerance,corrections,precision,reference,batch):
    begin = perf_counter()
    print('Stationary reaction',path,tolerance,precision,corrections,file=sys.stderr,flush=True)
    h,b,w,info = load(path)
    if not h.cfg.symmetric or h.weight is None:
        raise ValueError('Reciprocal sector required')
    original,_,_,_ = load(path)
    base = path.with_name(path.stem+'-'+reference+'-fields.npz')
    with np.load(base,allow_pickle=False) as f:
        target = f['x'][h.order]
        control = f['z']
    b = b[h.order]*h.weight[:,None]
    np.testing.assert_allclose(w[h.order],b,atol=1.e-14,rtol=1.e-13)
    bnorm = np.linalg.norm(b,axis=0)
    xnorm = np.linalg.norm(target,axis=0)
    stats = Stats()
    scenario = dict(**info,path=str(path),tolerance=tolerance,precision=precision,batch=batch,
                    corrections=corrections,reference=reference,columns=b.shape[1],n=len(h))
    start,cpu = perf_counter(),process_time()
    h.cfg.budget.enter('factorization',h.cfg.budget.limit)
    h.cfg.batch = batch
    steps = []
    if tolerance>0:
        sizes = drop(h,tolerance)
    else:
        sizes = dict(full_bytes=h.cfg.budget.bytes,reduced_bytes=h.cfg.budget.bytes)
    try:
        with patch.object(reciprocal,'MIN_SIZE',768):
            f = h.factor(stats,None)
    except ValueError as exc:
        return report('refused',begin,reason=str(exc),**scenario)
    setup,tcpu = perf_counter()-start,process_time()-cpu
    x = np.zeros_like(b)
    residual = b
    for i in range(corrections+1):
        then = perf_counter()
        x += f.solve(residual)
        solved = perf_counter()
        basic = inner(x,b)
        residual = b-action(original,x,precision=='single')
        updated = basic+inner(x,residual)
        # Relative to the target measurement there is also the small
        # defect of the target itself. Check all rows separately below.
        instant,cycles = perf_counter(),process_time()
        steps.append(dict(iteration=i,elapsed_s=instant-start,cpu_s=cycles-cpu,
                          solve_s=solved-then,evaluation_s=instant-solved,
                          peak_MiB=peak_mib(),raw=score(basic,control),
                          stationary=score(updated,control),
                          largest_residual=float(np.max(np.linalg.norm(residual,axis=0)/bnorm)),
                          current_change=float(np.max(np.linalg.norm(x-target,axis=0)/xnorm))))
    # Independent all-row audit in double including any rounding in the update.
    xx = np.empty_like(x)
    xx[h.order] = x
    send = np.empty_like(b)
    send[h.order] = b/h.weight[:,None]
    final = audit(original,send,xx)
    report('stationary',begin,**scenario,**sizes,**final,steps=steps,setup_s=setup,
           setup_cpu_s=tcpu,factor_bytes=f.bytes,max_rank=f.largest_rank,
           profile=stats.factor_detail)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('path',type=Path)
    p.add_argument('tolerance',type=float,help='Zero keeps the entire input at its original tolerance')
    p.add_argument('--corrections',default=1,type=int)
    p.add_argument('--precision',default='single',choices=('single','double'))
    p.add_argument('--reference',default='current')
    p.add_argument('--batch',type=int,default=96)
    run(**vars(p.parse_args()))
