"""Compare direct angular and frequency grids with one or two checked reductions."""
from __future__ import annotations

from argparse import ArgumentParser
from contextlib import nullcontext
from dataclasses import replace
from pathlib import Path
from time import perf_counter,process_time
from unittest.mock import patch
from collections import Counter
import sys

import numpy as np

from fullwave import solver
from orchestration.checks.full_wave import bodies
from .metrics import report
from .surface_angles import model
from . import band_models


SOURCES = dict(asymmetric=(.46,.52),bistatic=(.56,.62),varying=(.87,.93),
               pole=(1.306,1.326),wide=(1.21,1.43),box=(.59,.63))
SOURCES.update(band_models.LIMITS)


def physical(name,count):
    if name in band_models.LIMITS:
        return band_models.geometry(name,count)
    if name in ('pole','wide'):
        return bodies.ball_mesh(.1,3),np.arange(count)*360./count,[13.],{}
    return model('asymmetric' if name=='varying' else name,count)


def errors(x,y,freq,az,el):
    """Use the control peak at each frequency. Label numerical zeros separately."""
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError('Nonfinite sweep')
    y = np.broadcast_to(y,x.shape)
    peak = abs(y).max(axis=(0,1,3),keepdims=True)
    a,b = abs(x)/peak,abs(y)/peak
    ratio = 20*np.log10(np.maximum(a,1.e-15)/np.maximum(b,1.e-15))
    main = b>=.01
    zero = b<1.e-12
    weak = ~main&~zero
    d = abs(ratio)
    def worst(use):
        if not use.any():
            return {}
        i,j,k,p = np.unravel_index(np.where(use,d,-1.).argmax(),d.shape)
        return dict(ghz=float(freq[k]),az=float(az[i]),el=float(el[j]),channel=('VV','HH','VH','HV')[p],
                    signed_dB=float(ratio[i,j,k,p]),absolute_m=float(abs((x[i,j,k,p]-y[i,j,k,p]))))
    return dict(samples=int(x.size),main=int(main.sum()),weak=int(weak.sum()),zero=int(zero.sum()),
                leak_m=float(abs(x[zero]).max(initial=0.)),peak_relative=float((abs(x-y)/peak).max()),
                pct_1dB=float((d[main]<=1.).mean()*100),worst_dB=float(d[main].max()),
                weak_worst_dB=float(d[weak].max(initial=0.)),above_3dB=int((d[main]>3.).sum()),
                weak_over_3dB=int((d[weak]>3.).sum()),worst=worst(main),weak_worst=worst(weak))


def joint():
    """Opt in at the frequency-sampled points, retaining both independent checks."""
    one = solver._one_grid
    def trial(scene,g,n,opt,*args,**kw):
        return one(scene,g,n,replace(opt,frequency_tolerance=None),*args,**kw)
    return patch.object(solver,'_one_grid',trial)


def run(name,method,count,nfreq,tolerance,minimum,quality):
    t,az,el,model_args = physical(name,count)
    freq = np.linspace(*SOURCES[name],nfreq)
    # Keep the output frequency order different from evaluation order.
    freq = freq[np.random.default_rng(572).permutation(nfreq)]
    opts = dict(minimum=minimum,quality=quality,threads=4,algorithm='dense',
                angular_interpolation=method in ('angular','joint','native','joint-api'),
                band_mesh=method not in ('native','separate'))
    if method in ('separate','frequency','joint','joint-api'):
        opts['frequency_tolerance'] = tolerance
    Path('scratch').mkdir(exist_ok=True)
    common = Path('scratch')/f'spectrum-{name}-{count}-{nfreq}-{minimum}-{quality}.npy'
    meta = dict(name=name,method=method,count=count,nfreq=nfreq,limits=SOURCES[name],
                options=opts,control=str(common))
    print(f'{name} {method} {count} looks x {nfreq} frequencies',flush=True,file=sys.stderr)
    start,cpu = perf_counter(),process_time()
    try:
        with joint() if method=='joint' else nullcontext():
            out = solver.solve(t,freq,az,el,options=opts,progress=None,**model_args)
    except ValueError as exc:
        return report('refused',start,**meta,reason=str(exc))
    ticks,elapsed = process_time()-cpu,perf_counter()-start
    q = out.diagnostics
    direct = [d for d in q if d['algorithm']!='interpolated']
    checks = [d['frequency_check'] for d in q if 'frequency_check' in d]
    a = [d['angular'] for d in direct if 'angular' in d]
    rx = sum(d['independent_looks']+d.get('angular',{}).get('attempt_looks',0) for d in direct)
    alerts = Counter(z for d in direct for z in d['alerts'])
    runs = Counter(d.get('reason') for d in checks if d.get('reason'))
    x = out.field
    if method=='direct':
        np.save(common,x)
        y = x
    else:
        y = np.load(common)
    actual = errors(x,y,freq,az,el)
    exact = None
    truth = None
    if name in ('pole','wide'):
        truth = np.array([bodies.ball_field(.1,g) for g in freq])
    elif name in band_models.LIMITS:
        truth = band_models.series(name,freq)
        meta['policy'] = q[0]['frequency_policy']
        meta['bands'] = len({tuple(d['training']) for d in checks})
        meta['skipped'] = [int(i) for i,d in enumerate(q) if d['algorithm']=='interpolated']
        meta['direct_mhz'] = [float(1.e3*d['ghz']) for d in direct]
    if truth is not None:
        exact = errors(x,truth[:,None]*np.array([1.,1.,0.,0.]),freq,az,el)
    info = dict(wall_s=elapsed,cpu_s=ticks,solved=len(direct),directions=rx,
                meshes=sum(not d['mesh_reused'] for d in direct),
                dof=sorted(set(d['dof'] for d in direct)),alerts=dict(alerts),
                max_projected=max(d['relative_residual'] for d in direct),
                stages={k:sum(d['times'].get(k,0.) for d in direct) for k in
                        sorted({k for d in direct for k in d['times']})},
                mesh_s=sum(d['mesh_seconds'] for d in direct),reasons=dict(runs),
                angular=len(a),angle_fallbacks=sum(bool(z['fallback']) for z in a),
                angle_held=max([z['relative_floor'] for z in a] or [0.]),
                angle_peak=max([z['relative_peak'] for z in a] or [0.]),
                angle_tail=max([z['relative_tail'] for z in a] or [0.]),
                held=max([z.get('max_held_out_relative',0.) for z in checks] or [0.]),
                order_change=max([z.get('max_order_change',0.) for z in checks] or [0.]))
    report('spectrum',start,**meta,**info,difference=actual,series=exact)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=SOURCES)
    p.add_argument('method',choices=['direct','angular','frequency','joint','joint-api','separate','native'])
    p.add_argument('--count',type=int,default=720)
    p.add_argument('--nfreq',type=int,default=48)
    p.add_argument('--minimum',type=int,default=110)
    p.add_argument('--tolerance',type=float,default=.0002)
    p.add_argument('--quality',choices=['survey','standard'],default='survey')
    run(**vars(p.parse_args()))
