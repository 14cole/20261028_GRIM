"""Whole sweeps at fixed native worker count with different BLAS pools."""
from argparse import ArgumentParser
import os
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from .baseline import fixture
from .coated_suite import model
from .large_pec import load
from .mesh_trace import order
from .metrics import report,score
from .prism_sweeps import pack


def options(kind):
    if kind=='metal':
        return dict(threads=4),{}
    return (dict(threads=4,quality='survey',algorithm='symmetric',leaf_size=2048,
                 rank_tolerance=3.e-5,factor_tolerance=.03,projection_looks=181,
                 scratch_dir='scratch',pack_scratch=True,defer_merges=True,
                 cache_waves=False,correction_cache_gb=4.),model('loaded'))


def workers():
    """Linux process accounting. Each process has one solve."""
    if not hasattr(os,'sched_getaffinity'):
        return {}
    import resource
    from pathlib import Path
    stats = resource.getrusage(resource.RUSAGE_SELF)
    return dict(affinity=len(os.sched_getaffinity(0)),
                process_threads=len(list(Path('/proc/self/task').iterdir())),
                voluntary=stats.ru_nvcsw,preempted=stats.ru_nivcsw,
                system_s=stats.ru_stime,user_s=stats.ru_utime,
                blocks_read=stats.ru_inblock,blocks_written=stats.ru_oublock)


def case(kind,turn,ghz,plan):
    assert len({os.environ[k] for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')})==1
    mesh,az,el,_ = fixture('rocket',ghz)
    a,ia = np.unique(az,return_inverse=True)
    e,ie = np.unique(el,return_inverse=True)
    opts,extra = options(kind)
    stable = kind=='metal'
    if stable:
        key,source = f'default-{ghz:g}','current_fields.csv'
    else:
        key,source = ('loaded-dense-3' if ghz==3. else 'disk-4'),'inverse_fields.csv'
    control = load(key,source)
    meta = dict(kind=kind,turn=turn,ghz=ghz,options=opts,model=extra,stable=stable,source=source,key=key)
    meta['before'] = workers()
    start,cpu = perf_counter(),process_time()
    with order(stable):
        out = solve(mesh,[ghz],a,e,options=opts,plan=plan,progress=None,**extra)
    wall,ticks = perf_counter()-start,process_time()-cpu
    meta['after'] = workers()
    if plan:
        report('blas_plan',start,**meta,wall=wall,cpu_s=ticks,details=out[0])
        return
    got = out.field[ia.ravel(),ie.ravel(),0,:]
    scorecard = score(got[:,:2],control[:,:2])
    report('blas',start,**meta,wall=wall,cpu_s=ticks,details=out.diagnostics[0],values=pack(got),
           score=scorecard,peak_cross=float(abs(got[:,2:]).max()))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=('metal','skin'))
    p.add_argument('turn',type=int)
    p.add_argument('--ghz',type=float,choices=[3.,4.],default=3.)
    p.add_argument('--plan',action='store_true')
    case(**vars(p.parse_args()))
