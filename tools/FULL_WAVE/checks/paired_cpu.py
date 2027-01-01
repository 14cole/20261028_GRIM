"""Alternate complete projection paths within one mesh and physical strip.

Only for timings and verification. Retain the production result in the solve.
Both paths pay for integration and each allocation. Compare the stored matrix
before compression and the high precision witness projection separately.
"""
from argparse import ArgumentParser
from copy import copy
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import assembly,axial,solve
from fullwave.direct import Stats
from .baseline import fixture
from .coated_suite import model
from .combined import cfg
from .mesh_trace import order
from .metrics import peak_mib,report,score


def both(it,targets,cols,a,b,*,run,records,reverse):
    index = len(records)
    record = dict(i=index,height=len(it.rows),width=len(cols),forward=(index%2==0)!=reverse)
    base = []
    for t in targets:
        lo,hi = t.cols[[a,b]]
        base.append((slice(lo,hi),t.h.sketch[:,lo:hi].copy()))

    def reset():
        for t,(sl,before) in zip(targets,base,strict=True):
            t.h.sketch[:,sl] = before
            del t.data,t.projections

    def select(idx,source):
        part = assembly._Map(it.op.map[:,idx])
        return part,assembly.active_indices(part.a,it.op.nt)

    def measure(variant):
        trial = copy(it)
        trial.stats = Stats()
        trial.info = dict(integrated_entries=0)
        start,tic = perf_counter(),process_time()
        if variant=='legacy':
            with patch.object(it.op,'_select',select),patch.object(it.op,'selection',False):
                axial._reduce_separate(trial,targets,cols,a,b)
        else:
            run(trial,targets,cols,a,b)
        wall,cpu = perf_counter()-start,process_time()-tic
        record[variant] = dict(wall=wall,cpu=cpu,times=trial.stats.seconds,
                               high_water=peak_mib(),**trial.info)
        if variant=='release':
            for key,value in trial.info.items():
                it.info[key] = it.info.get(key,0)+value
            for key,value in trial.stats.seconds.items():
                times = it.stats.seconds
                times[key] = times.get(key,0.)+value
        return [(t.data,t.h.sketch[:,sl].copy()) for t,(sl,_) in zip(targets,base,strict=True)]

    first,second = ('legacy','release') if record['forward'] else ('release','legacy')
    left = measure(first)
    reset()
    right = measure(second)
    cells = 0
    err = peak = witness = 0.
    for (x,s),(y,t) in zip(left,right,strict=True):
        assert x.shape==y.shape and x.dtype==y.dtype==np.complex64
        cells += x.size
        for j in range(0,len(x),128):
            sl = slice(j,j+128)
            err = max(err,float(np.max(abs(x[sl]-y[sl]),initial=0.)))
            peak = max(peak,float(np.max(abs(x[sl]),initial=0.)))
            np.testing.assert_array_equal(x[sl],y[sl])
        witness = max(witness,float(np.max(abs(s-t),initial=0.)))
        np.testing.assert_allclose(s,t,atol=2.e-12,rtol=1.e-11)
    if first=='release':
        for t,(data,sketch) in zip(targets,left,strict=True):
            t.data = data
            t.h.sketch[:,t.selection] = sketch
    record.update(cells=cells,err=err,peak=peak,witness=witness)
    records.append(record)


def run(kind,reverse):
    ghz = 4.
    opts,ref = cfg(kind,'survey',ghz)
    inputs = {} if kind=='pec' else model('loaded')
    surface,az,el,_ = fixture('rocket',ghz)
    path = axial._reduce_exact
    records = []
    def paired(*args):
        return both(*args,run=path,records=records,reverse=reverse)
    tic,cpu = perf_counter(),process_time()
    with order(kind=='pec'),patch.object(axial,'_reduce_exact',paired):
        result = solve(surface,[ghz],az,[0.],options=opts,**inputs)
    time,ticks = perf_counter()-tic,process_time()-cpu
    value = result.field[:,0,0,:]
    assert np.all(el==0) and value.shape==ref.shape and records
    report('paired_cpu',tic,medium=kind,options=opts,reverse=reverse,panels=records,
           ghz=ghz,wall_s=time,cpu_s=ticks,details=result.diagnostics[0],
           channels=['VV','HH','VH','HV'],field=value.view(float).tolist(),
           cross_m=float(np.max(abs(value[:,2:]))),**score(value[:,:2],ref[:,:2]))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=['pec','skin'])
    p.add_argument('--reverse',action='store_true')
    run(**vars(p.parse_args()))
