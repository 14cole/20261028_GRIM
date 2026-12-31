"""Look for partial far siblings missed by whole-strip interpolation.

This is a cost screen. No far expansion is accepted for a production
solve on the basis of this test alone. Validation uses independent
columns. The full-row controls, compression and final field still
require separate tests.
"""
from argparse import ArgumentParser
from time import perf_counter,process_time
from types import SimpleNamespace

import numpy as np
from fullwave.axial import _layout,Interactions
from fullwave.direct import Stats
from .axial_cost import setup,groups
from .metrics import report


def run(kind,ghz,leaf,indices,minimum,quality,threads):
    tol = 1.e-5
    t = perf_counter()
    p = setup(ghz,kind,quality,leaf,tol,threads,None)
    cfg = p.diagnostics['hierarchy']
    symmetric = cfg['symmetric']
    count = 1<<cfg['depth']
    raw,cuts,_,x,sources,ends = _layout(p.operator,p.blocks,count,symmetric)
    pos = x[raw]
    opts = SimpleNamespace(tolerance=tol,cancel=None)
    config = dict(kind=kind,ghz=ghz,leaf=leaf,minimum=minimum,quality=quality,dof=p.operator.size,
                  strips=count,native_threads=threads,setup_s=perf_counter()-t)
    if not indices:
        indices = np.unique(np.r_[np.arange(0,count,8),count//2-2,count//2-1,count//2+1,count-1])
    for i in map(int,indices):
        tic,cpu = perf_counter(),process_time()
        lo,hi = cuts[i:i+2]
        m = int(hi-lo)
        stats = Stats()
        record = dict(trials=0,integrated_entries=0)
        rng = np.random.default_rng(7253+i)
        it = Interactions(p.operator,raw[lo:hi],np.empty(0,int),threads,opts,stats,record,rng)
        candidates = [[],[]]
        direct = []
        def columns(a,b):
            return sources[ends[a]:ends[b]]
        for a,b in sorted(groups(i,count)):
            if symmetric and b<=i:
                continue
            if pos[lo]-pos[cuts[b]-1]>=2.5:
                candidates[0].append((a,b))
            elif pos[cuts[a]]-pos[hi-1]>=2.5:
                candidates[1].append((a,b))
            else:
                direct.append((a,b))
        held = []
        def pilot(a,b,above):
            fit = it.pilot(columns(a,b),above)
            if fit is None:
                return None
            _,rows,error = fit
            held.append(float(error))
            return dict(first=a,last=b,rank=len(rows),columns=int(ends[b]-ends[a]),
                        gross=int((m-len(rows)-24)*(ends[b]-ends[a])),max_column=float(error))
        passed = []
        for side,intervals in enumerate(candidates):
            while intervals:
                fit = pilot(intervals[0][0],intervals[-1][1],bool(side))
                if fit is not None:
                    passed.append(fit)
                    break
                direct.append(intervals.pop(0 if side else -1))
        full = int(m*(len(sources)-ends[i] if symmetric else len(sources)))
        witness = int(24*len(sources) if symmetric else 0)
        whole = int(full+record['integrated_entries']+witness-sum(q['gross'] for q in passed))
        base = process_time()-cpu
        initial = record.copy()
        proposals = []
        for a,b in direct:
            if b-a<4 or ends[b]-ends[a]<minimum:
                continue
            above = a>i
            for q in (1,2,3):
                left,right = (a+(b-a)*q//4,b) if above else (a,b-(b-a)*q//4)
                prev = record['integrated_entries']
                fit = pilot(left,right,above)
                extra = record['integrated_entries']-prev
                proposals.append(dict(a=a,b=b,quarter=q,sampled=extra,accepted=fit))
                if fit is not None:
                    break
        partial = whole+record['integrated_entries']-initial['integrated_entries']
        partial -= sum(q['accepted']['gross'] for q in proposals if q['accepted'])
        report('split_pilot',tic,**config,strip=i,rows=m,whole_interpolants=passed,
               proposals=proposals,cpu_s=process_time()-cpu,base_cpu_s=base,
               max_column=max(held,default=0.),full=full,whole=whole,partial=partial,
               witness=witness,base=initial,times=stats.seconds,**record)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--kind',choices=('pec','loaded'),default='pec')
    p.add_argument('--ghz',type=float,default=10.)
    p.add_argument('--leaf',type=int,default=1280)
    p.add_argument('--quality',default='survey')
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--minimum',type=int,default=16000)
    p.add_argument('--indices',nargs='+',type=int)
    run(**vars(p.parse_args()))
