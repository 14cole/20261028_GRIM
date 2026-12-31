"""Time compression through the parent, a symmetric join and a known solve.

Use every strip of the physical off-diagonal block. Substitute simple
diagonal children to test the join without assembling those two systems.
"""
from argparse import ArgumentParser
from contextlib import ExitStack
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np
from fullwave.hierarchy import combine,Piece,Settings,Budget
from fullwave.lowrank import SymmetricJoin
from .bands import bands,CASES
from .join_trial import Diagonal
from .metrics import report,peak_mib


def blocks(ghz):
    tag = {4:'stack',6:'stack6'}[ghz]
    parts = []
    for i in range(4):
        with np.load(f'scratch/{tag}-{i}.npz') as data:
            group = [Piece(data.get(f'q{j}'),data[f'v{j}']) for j in range(len(data['ranks']))]
            assert [a.n for a in group]==list(data['heights'])
            parts.append(group)
    return parts


def score(parts,parent,count):
    """Reconstruct both products in double tiles. Use the original in the RHS."""
    m,n = parent.q.shape[0],parent.v.shape[1]
    gen = np.random.default_rng(521)
    x = gen.normal(size=(m+n,count))+1j*gen.normal(size=(m+n,count))
    b = np.zeros_like(x)
    energy = loss = 0.
    row = 0
    for group in parts:
        for part in group:
            sl = slice(row,row+part.n)
            q = part.q.astype(complex) if part.q is not None else None
            u = parent.q[sl].astype(complex)
            for pos in range(0,n,2048):
                cols = slice(pos,pos+2048)
                z = part.v[:,cols].astype(complex)
                a = z if q is None else q@z
                e = u@parent.v[:,cols].astype(complex)-a
                energy += np.vdot(a,a).real
                loss += np.vdot(e,e).real
            # Symmetry uses transpose, not conjugate transpose.
            y = part.v.astype(complex)
            t = y@x[m:]
            b[sl] = t if q is None else q@t
            b[m:] += y.T@(x[sl] if q is None else q.T@x[sl])
            row += part.n
    assert row==m
    # Bound ||A12||2 by ||A12||F, then choose a well-scaled test diagonal.
    d = np.full(m+n,1.5*np.sqrt(energy),np.complex64)
    b += d[:,None]*x
    return float(np.sqrt(loss/energy)),x,b.astype(np.complex64),d


def merge(pieces,cfg,depth,variant):
    steps = []
    def trial(a,tol,limit,cancel,**kw):
        out,steps[:] = bands(a,tol,limit,kw['batch'],CASES[variant],
                             normalize=variant=='norm',tail=variant.startswith('svd'))
        return out
    with ExitStack() as stack:
        if variant!='current':
            stack.enter_context(patch('fullwave.interpolation.interpolate',return_value=None))
            stack.enter_context(patch('fullwave.hierarchy.approximate',trial))
        previous = cfg.budget.compressed
        size = sum(p.bytes for p in pieces)
        start,cpu = perf_counter(),process_time()
        cfg.budget.remainder = 0.
        piece = combine(pieces.copy(),cfg,depth=depth)
        wall,ticks = perf_counter()-start,process_time()-cpu
    if piece is None:
        raise ValueError('Parent compression was uneconomical')
    info = dict(method=variant,compressed=bool(cfg.budget.compressed>previous),steps=steps,
                input_bytes=size,output_bytes=piece.bytes,rank=len(piece.v),
                local_error=cfg.budget.remainder,wall_s=wall,cpu_s=ticks)
    return piece,info


def run(ghz,method,scope,count):
    parts = blocks(ghz)
    m = sum(a.n for group in parts for a in group)
    n = parts[0][0].v.shape[1]
    meta = dict(ghz=ghz,shape=[m,n],variant=method,scope=scope,columns=count)
    cfg = Settings(np.complex64,1.e-5,1100,96,Budget(8_000_000_000),None,symmetric=True)
    cfg.budget.add(sum(p.bytes for group in parts for p in group))
    clock = perf_counter()
    pieces,log = [],[]
    try:
        for i,group in enumerate(parts):
            variant = method if i==3 and scope in ('near','both') else 'current'
            piece,record = merge(group,cfg,1,variant)
            pieces.append(piece)
            log.append(record)
        del piece
        variant = method if scope in ('parent','both') else 'current'
        whole,result = merge(pieces,cfg,0,variant)
    except ValueError as exc:
        return report('refused',clock,**meta,reason=str(exc),children=log)
    assert cfg.budget.bytes==whole.bytes
    del pieces
    work_peak = peak_mib()
    before = perf_counter()
    error,x,b,d = score(parts,whole,count)
    del parts
    checking = perf_counter()-before
    left,right = Diagonal(d[:m]),Diagonal(d[m:])
    begin,cpu = perf_counter(),process_time()
    factor = SymmetricJoin(left,right,whole,None)
    op_wall = perf_counter()-begin
    del whole
    solve = perf_counter()
    answer = factor.solve(b)
    solve_wall = perf_counter()-solve
    op_cpu = process_time()-cpu
    relative = float(np.max(np.linalg.norm(answer-x,axis=0)/np.linalg.norm(x,axis=0)))
    ticks = sum(r['cpu_s'] for r in log)+result['cpu_s']+op_cpu
    elapsed = sum(r['wall_s'] for r in log)+result['wall_s']+op_wall+solve_wall
    report('band_chain',clock,**meta,children=log,parent=result,check_s=checking,
           compress_MiB=work_peak,op_cpu=op_cpu,factor_bytes=factor.bytes,join_s=op_wall,
           solve_s=solve_wall,cpu_s=ticks,wall_s=elapsed,lifted=error,solve_error=relative)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('ghz',type=int,choices=[4,6])
    p.add_argument('method',choices=['current',*CASES])
    p.add_argument('--scope',default='near',choices=['near','both','parent'])
    p.add_argument('--count',default=181,type=int)
    run(**vars(p.parse_args()))
