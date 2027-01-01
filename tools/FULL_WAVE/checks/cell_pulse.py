"""Compare volume pulse integration choices through exact sphere scattering."""
from argparse import ArgumentParser
from functools import partial
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import solve
from orchestration.checks.full_wave.bodies import ball_mesh
from .galerkin import product_kernel
from .metrics import report
from . import octant_control
from .tensor_cases import directions,compare
from .tensor_reference import R,CENTER,Profile,PROFILES,material,C0,coefficients,pattern


MEDIA = dict(electric=(Profile((2.25,0.,0.),(1.,0.,0.)),'none'),
             magnetic=(Profile((2.25,0.,0.),(1.18,0.,0.)),'none'),
             dense=(Profile((3.75,0.,0.),(1.,0.,0.)),'none'),
             mapped=(PROFILES['constant'],'linear'),radial=(PROFILES['radial'],'smooth'))
EXPERIMENTS = {'center':{},'scaled':{},'radiation':{},'cell':{},
               'small':dict(method='cell',depth=1),'wide':dict(method='cell',depth=6)}


def problem(name,ka,resolution,subdivision):
    q,mapping = MEDIA[name]
    analytic = name not in ('mapped','radial')
    if analytic:
        spec = dict(eps=dict(diagonal=[q.eps[0]]*3))
        if q.mu[0]!=1.:
            spec.update(mu=q.mu[0])
    else:
        spec = dict(eps=material(q.eps,mapping),mu=material(q.mu,mapping))
    az,el,tx = directions(False)
    f = ka*C0/(2*np.pi*R*1.e9)
    options = dict(threads=1,power_check='lossless' if analytic else 'passive')
    if resolution.isdigit():
        options.update(volume_cells=int(resolution))
    else:
        options.update(quality=resolution)
        # Preserve historical pulse grids when resolution defaults evolve.
        if resolution in ('standard','fine'):
            options.update(volume_cells=16 if resolution=='standard' else 24,volume_extrapolate=True)
        elif resolution=='survey':
            options.update(volume_extrapolate=False)
    job = dict(mesh=ball_mesh(R,subdivision)+CENTER,frequencies=[f],azimuths=az,elevations=el,
               transmitter=tx,materials={'a':spec},blocks={'*':dict(minus='a',plus='air')},
               progress=None,options=options)
    def series(degree,tol):
        ab = coefficients(q,ka,degree,tol,analytic=analytic)
        return pattern(ab,ka/R,np.repeat(az,len(el)),np.tile(el,len(az)),tx)
    ref = series(26,1.e-12)
    return job,ref,float(abs(ref-series(18,1.e-9)).max())


def run(name,ka,resolution,method,order,subdivision):
    job,ref,change = problem(name,ka,resolution,subdivision)
    params = dict(method=method,order=order)
    params.update(EXPERIMENTS[method])
    meta = dict(medium=name,ka=ka,resolution=resolution,method=method,params=params,
                ghz=job['frequencies'][0],subdivision=subdivision,options=job['options'],
                reference_change_m=change)
    start = perf_counter()
    t = process_time()
    with patch('fullwave.volume.Convolution',octant_control.Convolution), \
         patch.object(octant_control,'kernel',partial(product_kernel,**params)):
        try:
            result = solve(**job)
        except ValueError as exc:
            report('pulse_refused',start,**meta,cpu_s=process_time()-t,reason=str(exc))
            return
    cpu_s = process_time()-t
    wall = perf_counter()-start
    x = result.field[:,:,0].reshape(-1,4)
    data = compare(x,ref,False)
    report('pulse',start,**meta,**data,detail=result.diagnostics[0],cpu_s=cpu_s,wall=wall,
           test=np.ascontiguousarray(x).view(float).tolist(),truth=np.ascontiguousarray(ref).view(float).tolist())


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=MEDIA)
    p.add_argument('ka',type=float)
    p.add_argument('resolution')
    p.add_argument('method',choices=EXPERIMENTS)
    p.add_argument('--order',type=int,default=8)
    p.add_argument('--subdivision',type=int,default=4)
    run(**vars(p.parse_args()))
