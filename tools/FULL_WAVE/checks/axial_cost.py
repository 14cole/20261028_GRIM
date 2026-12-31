"""Pilot selected assembly strips without allocating the full hierarchy.

Measure actual ranks against independent *columns* only. This is a plan
experiment, not a field result or a replacement for the row check during
a complete solve. Include leading and trailing strips and the tail fins.
"""
from argparse import ArgumentParser
from time import perf_counter
from types import SimpleNamespace
import json
import numpy as np

from fullwave.axial import Interactions,_layout
from fullwave.direct import Stats
from fullwave.solver import _model, _input, _preflight, Options
from .baseline import fixture
from .coated_suite import model
from .metrics import report


def setup(ghz,kind,quality,leaf,tol,threads,spacing):
    mesh = fixture('rocket',ghz)[0]
    opt = Options(quality=quality,algorithm='axial' if kind=='pec' else 'symmetric',
                  threads=threads,scratch_dir='scratch',leaf_size=leaf,rank_tolerance=tol,
                  miter_limit=12.,spacing=spacing)
    props = {} if kind=='pec' else model(kind)
    scene = _model(*_input(mesh,'m'),props.get('blocks'),props.get('materials',{}),'.',opt,None,ghz)
    return _preflight(scene,ghz,181,opt,None,None)


def groups(i,n):
    """Complete off-diagonal siblings of leaf i."""
    width = 1
    while width<n:
        first = (i//width^1)*width
        yield first,first+width
        width *= 2


def trial(p,props,stride,threads,indices,gap):
    cfg = p.diagnostics['hierarchy']
    symmetric = cfg['symmetric']
    count = 1<<cfg['depth']
    raw,cuts,parts,x,sources,ends = _layout(p.operator,p.blocks,count,symmetric)
    pos = x[raw]
    opt = SimpleNamespace(tolerance=cfg['tolerance'],cancel=None)
    rng = np.random.default_rng(983)
    selected = range(count) if stride<=1 else sorted(set([0,count-1,*range(stride//2,count,stride)]))
    if indices:
        selected = indices
    for i in selected:
        start = perf_counter()
        info = dict(trials=0,integrated_entries=0)
        lo,hi = cuts[i:i+2]
        stats = Stats()
        it = Interactions(p.operator,raw[lo:hi],np.empty(0,int),threads,opt,stats,info,rng)
        candidates = [[],[]]
        for a,b in sorted(groups(i,count)):
            if symmetric and b<=i:
                continue
            if pos[lo]-pos[cuts[b]-1]>=gap:
                candidates[0].append((a,b))
            if pos[cuts[a]]-pos[hi-1]>=gap:
                candidates[1].append((a,b))
        accepted = []
        savings = 0
        for side,intervals in enumerate(candidates):
            while intervals:
                a,b = intervals[0][0],intervals[-1][1]
                cols = sources[ends[a]:ends[b]]
                pilot = it.pilot(cols,bool(side))
                if pilot is not None:
                    coeff,rows,error = pilot
                    savings += (hi-lo-len(rows)-24)*len(cols)
                    accepted.append(dict(side=side,rank=len(rows),columns=len(cols),
                                         error=float(error),lo=a,hi=b))
                    break
                intervals.pop(0 if side else -1)
        ncols = len(sources)-ends[i] if symmetric else len(sources)
        full = int((hi-lo)*ncols)
        witness = 24*len(sources) if symmetric else 0
        report('axial_pilot',start,**props,strip=int(i),strips=count,rows=int(hi-lo),gap=gap,
               axis_wavelengths=[float(pos[lo]),float(pos[hi-1])],times=stats.seconds,
               accepted=accepted,full=full,witness=witness,predicted=int(
                   full-savings+info['integrated_entries']+witness),**info)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=10.)
    p.add_argument('--kind',choices=['pec','loaded','layer'],default='pec')
    p.add_argument('--quality',default='survey')
    p.add_argument('--leaf',type=int,default=1280)
    p.add_argument('--tol',type=float,default=1.e-5)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--spacing',type=float)
    p.add_argument('--stride',type=int,default=8)
    p.add_argument('--indices',type=int,nargs='*')
    p.add_argument('--gap',type=float,default=2.5)
    args = p.parse_args()
    kw = {k:getattr(args,k) for k in ('ghz','kind','quality','leaf','tol','threads','spacing')}
    tic = perf_counter()
    target = setup(**kw)
    props = dict(ghz=args.ghz,kind=args.kind,quality=args.quality,leaf=args.leaf,tol=args.tol,
                 dof=target.operator.size,spacing=args.spacing,native_threads=args.threads,
                 setup_s=perf_counter()-tic)
    trial(target,props,args.stride,args.threads,args.indices,args.gap)
