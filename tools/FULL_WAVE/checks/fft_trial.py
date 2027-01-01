"""Full-volume profiling against exact sphere fields and a fixed operator."""
from argparse import ArgumentParser
from collections import defaultdict
from contextlib import ExitStack
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import solve,volume
from fullwave.files import frame
from orchestration.checks.full_wave.bodies import ball_mesh
from . import fft_control
from .equations import transmission
from .metrics import report,score
from .prism_sweeps import pack
from .tensor_reference import PROFILES,material,fields,R,CENTER,C0


def target(name,count,ka):
    az = (np.arange(count)*137.508+13.2)%360.
    el = np.array([13.1])
    g = ka*C0/(2.e9*np.pi*R)
    if name=='electric':
        eps = 2.5-.1j
        medium = dict(eps=eps)
        z = R*transmission(np.array([ka]),eps,1.,'exact')[0][0]
        phase = np.exp(2j*ka/R*(frame(az,el)[0]@CENTER))
        truth = np.broadcast_to((z*phase)[:,None],(count,2))
    else:
        profile = PROFILES[name]
        medium = dict(eps=material(profile.eps,'linear'),mu=material(profile.mu,'linear'))
        truth = fields(name,g,az,np.full_like(az,el[0]),degree=21,tolerance=1.e-12)[:,:2]
    mesh = ball_mesh(R,3)+CENTER
    args = dict(mesh=mesh,frequencies=[g],azimuths=az,elevations=el,progress=None,
                materials={'body':medium},blocks={'*':dict(minus='body',plus='air')})
    return args,truth


def run(name,size,count,ka,method,threads,turn):
    args,truth = target(name,count,ka)
    opts = dict(threads=threads,volume_cells=size,angular_interpolation=False)
    extra = {}
    if method=='original':
        mod,cls = fft_control,fft_control.Convolution
    elif method=='release':
        # Preserve the full spectrum release of the pruning experiment.
        from . import octant_control
        mod,cls = octant_control,octant_control.Convolution
    else:
        from . import fft_ops
        mod,cls = fft_ops,fft_ops.variant(method,threads,extra)
    meta = dict(name=name,size=size,ka=ka,count=count,method=method,turn=turn,options=opts)
    wall,cpu,calls = (defaultdict(float) for _ in range(3))
    def meter(key,func):
        def measured(*a,**kw):
            tic,stamp = perf_counter(),process_time()
            try:
                return func(*a,**kw)
            finally:
                calls[key] += 1
                wall[key] += perf_counter()-tic
                cpu[key] += process_time()-stamp
        return measured
    with ExitStack() as ctx:
        ctx.enter_context(patch.object(volume,'Convolution',cls))
        for item,keys in [(volume,('_grid','_apply','_fields','gmres')),
                           (mod,('fftn','ifftn','fft','ifft')),
                           (cls,('__init__','apply'))]:
            for key in keys:
                if hasattr(item,key):
                    ctx.enter_context(patch.object(item,key,meter(key,getattr(item,key))))
        start,tick = perf_counter(),process_time()
        out = solve(**args,options=opts)
        seconds,proc = perf_counter()-start,process_time()-tick
    x = out.field.reshape(-1,4)
    d = out.diagnostics[0]
    assert np.isfinite(x).all() and d['relative_residual']<=2.1e-7
    report('spectral',start,**meta,wall=wall,cpu_times=cpu,calls=calls,wall_s=seconds,cpu_s=proc,
           ghz=args['frequencies'][0],field=pack(x),truth=pack(truth),details=d,extra=extra,
           cross_m=abs(x[:,2:]).max(),**score(x[:,:2],truth))


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('name',choices=['electric','constant','radial','contrast'])
    p.add_argument('size',type=int)
    p.add_argument('method',nargs='?',default='original')
    p.add_argument('--ka',type=float,default=1.48)
    p.add_argument('--count',type=int,default=3)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--turn',type=int,default=1)
    run(**vars(p.parse_args()))
