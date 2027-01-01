"""Closed PEC support with a matching physical coating. Vary only the field spaces."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from .bevel_report import lookup
from .bevel_wave import surface
from .gradient_stack import use,EXTRA
from .metrics import report,score
from .prism_sweeps import inputs,pack


def run(name,method,n,sides,minimum,quality,threads,plan,precision,algorithm,elev):
    if name=='point':
        obj,spec = surface('point',sides,False)
        ghz = 1.7
        az,el = [0.],90.-np.arange(181)
        refs = {'G64':lookup('point-G64')}
    else:
        obj,az,el,spec,ghz,refs = inputs(name,1.5,quality)
    if elev is not None:
        el = np.asarray(elev)
        refs = {}
    options = dict(threads=threads,quality=quality,minimum=minimum,precision=precision,miter_limit=12.,
                   angular_interpolation=False,algorithm=algorithm)
    if method!='surface':
        options.update(prism_intervals=n)
    kwargs = dict(name=name,ghz=ghz,method=method,n=n,sides=sides,options=options,
                  az=np.asarray(az).tolist(),el=np.asarray(el).tolist())
    start,cpu = perf_counter(),process_time()
    try:
        with use('linear' if method=='surface' else method):
            result = solve(obj,[ghz],az,el,options=options,plan=plan,**spec)
    except (ArithmeticError,ValueError,MemoryError,RuntimeError) as e:
        return report('refused',start,**kwargs,reason=str(e))
    if plan:
        return report('plan',start,**kwargs,details=result[0])
    wall,duration = perf_counter()-start,process_time()-cpu
    field = result.field[:,:,0,:].reshape(-1,4)
    assert np.isfinite(field).all()
    scores = {k:score(field[:,:2],v) for k,v in refs.items()}
    report('layer',start,**kwargs,wall=wall,cpu_s=duration,details=result.diagnostics[0],
           scores=scores,fields=pack(field),controls={k:pack(v) for k,v in refs.items()})


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=('point','sphere','can','rocket'))
    p.add_argument('method',choices=['linear','surface',*EXTRA])
    p.add_argument('n',type=int)
    p.add_argument('--sides',type=int,default=24)
    p.add_argument('--minimum',type=int,default=150)
    p.add_argument('--quality',choices=['survey','standard','fine'],default='survey')
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--plan',action='store_true')
    p.add_argument('--precision',default='double')
    p.add_argument('--algorithm',default='dense')
    p.add_argument('--elev',type=float,nargs='+')
    run(**vars(p.parse_args()))
