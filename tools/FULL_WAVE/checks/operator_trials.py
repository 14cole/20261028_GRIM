"""End-to-end comparison of field, operator and inverse reuse on the same band mesh."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
from time import perf_counter,process_time

import numpy as np
from fullwave import solve
from orchestration.checks.full_wave import bodies
from .spectrum import physical,SOURCES,errors
from .band_models import series
from .metrics import report
from .operator_band import Sweep

METHODS = ('fresh','nearby','matrix','combined','fields','joint')


def run(name,method,count,nfreq,minimum,nodes,threads,threshold):
    shape,az,el,options = physical(name,count)
    f = np.linspace(*SOURCES[name],nfreq)
    cfg = dict(algorithm='dense',precision='double',threads=threads,minimum=minimum,
               quality='survey',angular_interpolation=True,band_mesh=True)
    if method in ('fields','joint'):
        cfg['frequency_tolerance'] = 2.e-4
    filename = Path('scratch')/f'op-{name}-{count}-{nfreq}-{minimum}'
    common = str(filename)+'-fresh.npy'
    save = str(filename)+f'-{method}-{nodes}.npy'
    if method=='fresh':
        save = common
    direct = method in ('fresh','fields')
    active = method in ('matrix','combined','joint')
    tic,cpu = perf_counter(),process_time()
    sample = Sweep(f,nodes if active else 0,reuse=method in ('nearby','combined'),threshold=threshold)
    if method=='joint':
        # The public scheduler chooses its own training set and validates
        # on the exact intervening holdouts. Choose interpolation nodes
        # among those that are visited first (Chebyshev extrema in order).
        if nodes!=11:
            raise ValueError('Use eleven nodes for the combined schedule')
        sample.order = np.arange(nfreq)
    with nullcontext() if direct else sample.active():
        out = solve(shape,f[sample.order],az,el,options=cfg,progress=None,**options)
    wall,ticks = perf_counter()-tic,process_time()-cpu
    field = out.field[:,:,np.argsort(sample.order)]
    np.save(save,field)
    control = field if save==common else np.load(common)
    results = errors(field,control,f,az,el)
    exact = None
    if name in ('pole','wide','wall'):
        truth = (series(name,f) if name=='wall' else
                 np.array([bodies.ball_field(.1,g) for g in f]))
        exact = errors(field,truth[:,None]*np.array([1.,1.,0.,0.]),f,az,el)
    solved = [d for d in out.diagnostics if d['algorithm']!='interpolated']
    timings = Counter()
    for d in solved:
        timings.update(d['times'])
    alerts = sorted({s for d in out.diagnostics for s in d['alerts']})
    assert len({d['dof'] for d in solved})==1
    assert all(d['mesh_reused'] for d in solved[1:])
    report('operators',tic,name=name,method=method,count=count,nfreq=nfreq,minimum=minimum,nodes=nodes,
           limits=SOURCES[name],options=cfg,threshold=threshold,path=save,elapsed=wall,cpu_s=ticks,
           dof=solved[0]['dof'],solved=len(solved),alerts=alerts,profile=dict(timings),checks=sample.log,
           estimated_bytes=max(d['estimated_bytes'] for d in solved),
           residual=max(d['relative_residual'] for d in solved),exact=exact,**results)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=['asymmetric','bistatic','varying','box','pole','wide','wall','film','hard'])
    p.add_argument('method',choices=METHODS)
    p.add_argument('--count',type=int,default=360)
    p.add_argument('--nfreq',type=int,default=37)
    p.add_argument('--nodes',type=int,default=6)
    p.add_argument('--minimum',type=int,default=480)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--threshold',type=float,default=2.e-7)
    Path('scratch').mkdir(exist_ok=True)
    run(**vars(p.parse_args()))
