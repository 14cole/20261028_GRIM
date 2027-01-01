"""Check the air and interface stresses on oblique monostatic cuts."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time

import numpy as np

from fullwave import solve
from . import gaps
from .metrics import report
from .traction import collect,restore


def pair(kind,mm):
    balls,data = gaps.model(kind,.001*mm)
    mesh = gaps.geometry(balls,'ico')
    with np.load(Path('scratch')/f'pair-{kind}-{mm:g}mm.npz') as fd:
        ref = fd['truth']
        ref_error = float(abs(ref-fd['prev']).max()/abs(ref).max())
    labels = [b.medium for b in balls]
    other = dict(gap=mm,kind=kind,ref_error=ref_error)
    return mesh,gaps.GHZ,gaps.AZ,gaps.EL,data,labels,ref,other


LEVELS = dict(tiny=dict(minimum=280,spacing=.22,grading=.8),
              mid=dict(minimum=1000,spacing=.18,grading=.65),
              regular={})


def run(kind,mm,level,threads,plan):
    mesh,ghz,az,el,data,media,truth,meta = pair(kind,mm)
    opt = dict(angular_interpolation=False,threads=threads,**LEVELS[level])
    label = f'{kind}-{mm:g}-{level}'
    stat = dict(label=label,level=level,options=opt,ghz=ghz,**meta)
    values,stats = [],[]
    start,work = perf_counter(),process_time()
    with collect(media,values,stats):
        try:
            result = solve(mesh,[ghz],az,el,**data,options=opt,plan=plan,progress=None)
        except ValueError as exc:
            return report('refused',start,**stat,reason=str(exc))
    if plan:
        return report('plan',start,**stat,details=result[0])
    d, = result.diagnostics
    v, = values
    f = result.field.reshape(-1,4)
    restore(v,np.repeat(az,len(el)),np.tile(el,len(az)),ghz,d)
    np.testing.assert_allclose(v['field'],f,atol=1.e-10*abs(f).max(),rtol=0.)
    np.savez(Path('scratch')/f'traction-{label}.npz',az=az,el=el,reference=truth,**v)
    def err(a,b):
        return float(abs(a-b).max()/abs(b).max())
    report('traction',start,**stat,details=d,cpu_s=process_time()-work,
           **stats[0],error=err(f,truth),discrepancy={n:err(v[n],f) for n in ('normal','air','jump')})


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=gaps.LOAD)
    p.add_argument('mm',type=float)
    p.add_argument('level',choices=LEVELS)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
