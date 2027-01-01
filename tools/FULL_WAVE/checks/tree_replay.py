"""Measure alternatives on identical physical factor trees, with full checks."""
from __future__ import annotations

from argparse import ArgumentParser
from contextlib import contextmanager, ExitStack
import cProfile
import sys
from pathlib import Path
from pstats import Stats as ProfileStats
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import hierarchy, lowrank, blocked, reciprocal
from fullwave.direct import Stats
from .bands import bands, CASES
from .metrics import report,score,peak_mib
from .tree_data import load,audit


QUARTERS = {'quarter':'current','q2':'two','q3':'tri','qsvd':'svd3','qnorm':'norm'}
LEAVES = {'dense25':2500,'dense5':5000,'dense10':10000,'denseAuto':10000,
          'denseMixed':10000,'denseCost':10000}
KERNELS = ('panels','wide','single','column','ldl','lu','medium','packed256','packed768','responses')


@contextmanager
def alternative(h,variant,details,*,minrows=800,shape=3.,batch=96):
    """Change exactly one operation, leaving setup and strip inputs fixed."""
    ordinary = lowrank.approximate
    selected = variant
    merge = hierarchy.combine
    def quarters(parts,cfg,*,depth=0,storage_limit=None):
        nonlocal selected
        if storage_limit is not None or depth or len(parts)<8:
            return merge(parts,cfg,depth=depth,storage_limit=storage_limit)
        if not cfg.symmetric:
            raise ValueError('Trial is restricted to upper blocks')
        # Match the production split with the order fixed by physical
        # strips. Only the quarter nearest the diagonal changes method.
        bounds = [len(parts)*i//4 for i in range(5)]
        reduced = []
        for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
            selected = QUARTERS[variant] if i==3 else 'current'
            group = parts[a:b]
            result = merge(group,cfg,depth=1)
            if result is None:
                reduced.extend(group)
            else:
                reduced.append(result)
            del group,result
            parts[a:b] = [None]*(b-a)
        selected = variant
        parts[:] = reduced
        del reduced
        return merge(parts,cfg)
    def compress(a,tol,limit,cancel,**kw):
        start,cpu = perf_counter(),process_time()
        method = 'original'
        m,n = a.shape
        result = None
        if selected in CASES and m>=minrows and n>=m*shape:
            if not h.cfg.symmetric:
                raise ValueError('Band order here assumes an upper block')
            method = selected
            result,_ = bands(a.copy(order='F'),tol,limit,kw['batch'],CASES[selected],
                             normalize=selected=='norm',tail=selected.startswith('svd'))
            if result is None:
                method += '-miss'
        if result is None:
            if variant=='adaptive':
                kw['adaptive'] = True
                method = variant
            result = ordinary(a,tol,limit,cancel,**kw)
        details.append(dict(rows=m,cols=n,tol=tol,method=method,rank=len(result[1]) if result else 0,
                            error=result[2] if result else None,wall_s=perf_counter()-start,
                            cpu_s=process_time()-cpu))
        return result
    parent_factor = hierarchy.Node.factor
    def skip_tight(node,cfg):
        # Directly expand high-rank nodes before recompression.
        if node.children is not None and node.n<=LEAVES[variant]:
            ratio = sum(len(p.v) for p in node.upper)/node.n
            # Thresholds for the sum of input ranks per full node.
            threshold = {'denseAuto':.19,'denseMixed':.15,'denseCost':.23}.get(variant,0.)
            if ratio>=threshold:
                return node.dense(cfg)
        return parent_factor(node,cfg)
    plain_sub = blocked.substitute
    plain_dec = blocked.decompose
    def panels(a,piv,rhs,panel=384,cancel=None,*,overwrite=False):
        width = 128 if variant=='panels' else (768 if variant in ('wide','packed768') else 256)
        return plain_sub(a,piv,rhs,panel=width,cancel=cancel,overwrite=overwrite)
    def decompose(a,panel=256,cancel=None):
        return plain_dec(a,192,cancel)
    with ExitStack() as stack:
        h.cfg.batch = batch
        if variant in LEAVES:
            stack.enter_context(patch.object(hierarchy.Node,'factor',skip_tight))
        if variant in ('panels','wide','medium','packed256','packed768'):
            stack.enter_context(patch.object(blocked,'substitute',panels))
            stack.enter_context(patch.object(blocked,'decompose',decompose))
        # Freeze the threshold used by the original, pre-tuning control.
        if variant=='responses':
            stack.enter_context(patch.object(h.cfg,'compress_joins',True))
        threshold = 768 if variant in ('ldl','packed256','packed768','responses') else 1536
        stack.enter_context(patch.object(reciprocal,'MIN_SIZE',10**9 if variant=='lu' else threshold))
        if variant=='single':
            stack.enter_context(patch.object(blocked,'_PRODUCT_WORK',1_280_000_000))
        if variant=='column':
            stack.enter_context(patch.object(blocked,'_PRODUCT_WORK',96_000_000))
        if variant=='plain':
            stack.enter_context(patch('fullwave.interpolation.interpolate',return_value=None))
        if variant in QUARTERS:
            stack.enter_context(patch.object(hierarchy,'combine',quarters))
        stack.enter_context(patch.object(hierarchy,'approximate',compress))
        yield


def run(path,variant,label,reference,profile,minrows,shape,batch):
    print(f"Replaying {path.name} with {label}",file=sys.stderr,flush=True)
    reference = path.with_name(path.stem+'-'+reference+'-fields.npz')
    final = path.with_name(path.stem+'-'+label+'-fields.npz')
    begin = perf_counter()
    h,b,w,meta = load(path)
    tag = dict(**meta,path=str(path),variant=variant,label=label,batch=batch,minrows=minrows,
               shape_ratio=shape,n=len(h),columns=b.shape[1],reference=str(reference))
    stats = Stats(progress=lambda msg: print(msg,file=sys.stderr,flush=True))
    rows = []
    clock = cProfile.Profile() if profile else None
    initial = h.cfg.budget.bytes
    try:
        h.cfg.budget.enter('factorization',h.cfg.budget.limit)
        with alternative(h,variant,rows,minrows=minrows,shape=shape,batch=batch):
            if clock is not None:
                clock.enable()
            start,cpu = perf_counter(),process_time()
            fact = h.factor(stats,None)
            setup,scpu = perf_counter()-start,process_time()-cpu
            h.cfg.budget.enter('substitution',h.cfg.budget.limit)
            now,begin_cpu = perf_counter(),process_time()
            x = h.solve(b,stats,None,fact)
            wall,ticks = perf_counter()-now,process_time()-begin_cpu
            if clock is not None:
                clock.disable()
                clock.dump_stats(str(path.with_name(path.stem+'-'+label+'.prof')))
    except ValueError as exc:
        return report('refused',begin,**tag,reason=str(exc),reductions=rows)
    size,rank = fact.bytes,fact.largest_rank
    h.cfg.budget.finish_factor(fact)
    assert not h.cfg.budget.bytes
    del fact
    info = dict(method_s=wall+setup,method_cpu_s=ticks+scpu,factor_s=setup,factor_cpu_s=scpu,
                solve_s=wall,solve_cpu_s=ticks,input_size=initial,factor_bytes=size,
                factor_peak_MiB=peak_mib(),max_rank=rank,budget_peak=h.cfg.budget.peak,
                profile=stats.factor_detail,times=stats.seconds,projected=stats.residual,
                row_id=h.cfg.budget.row_interpolation,reductions=rows,
                packed=h.cfg.budget.reciprocal)
    if variant=='responses':
        info['responses'] = h.cfg.budget.responses
    if profile:
        info['instrumented'] = True
        records = ProfileStats(clock).stats
        parts = []
        for (filename,line,func),(ncalls,count,self_s,total,_) in records.items():
            if 'fullwave/' in filename.replace('\\','/'):
                parts.append(dict(module=Path(filename).name,name=func,line=line,calls=count,
                                  elapsed_s=total,own_s=self_s))
        info['profiled_functions'] = sorted(parts,key=lambda r:-r['elapsed_s'])[:35]
    del h
    # Reopen the original strips, including all rows outside the test
    # projection. Check the computed currents in double precision.
    h,orig,test,_ = load(path)
    np.testing.assert_array_equal(orig,b)
    np.testing.assert_array_equal(test,w)
    diagnostics = audit(h,b,x)
    # Complex contribution of individual nonzero incident columns.
    # This is only one sector. Full monostatic RCS needs the sector sum.
    z = np.sum(x*w,axis=0)
    if reference==final:
        reference_data = dict(z=z,x=x)
    else:
        with np.load(reference,allow_pickle=False) as f:
            reference_data = dict(z=f['z'],x=f['x'])
    base = reference_data['x']
    current_error = np.linalg.norm(x-base,axis=0)/np.linalg.norm(base,axis=0)
    np.savez(final,z=z,x=x)
    report('tree',begin,**tag,**info,**diagnostics,**score(z,reference_data['z']),
           current_change=float(current_error.max()),field_file=str(final))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('path',type=Path)
    p.add_argument('variant',choices=['current','plain','adaptive',*CASES,*QUARTERS,*LEAVES,*KERNELS])
    p.add_argument('--label')
    p.add_argument('--reference',default='current')
    p.add_argument('--profile',action='store_true')
    p.add_argument('--minrows',type=int,default=800)
    p.add_argument('--shape',type=float,default=3.)
    p.add_argument('--batch',type=int,default=96)
    args = p.parse_args()
    args.label = args.label or args.variant
    run(**vars(args))
