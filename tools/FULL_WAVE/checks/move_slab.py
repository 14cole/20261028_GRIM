"""Move a material band through the same Cartesian grid and score complex phase."""
from argparse import ArgumentParser
from time import perf_counter

import numpy as np

from fullwave import solve
from fullwave.files import frame
from fullwave.materials import C0
from orchestration.checks.full_wave.bodies import box
from .metrics import report,score
from .rocket_report import read
from .subcell import AZ,EL,G,SIDE,model


OFFSETS = [0.,1.25,2.5,4.75,7.35,8.333,11.,16.9,23.85,26.31]


def control(mm):
    data = read('results/slab_pilot.jsonl')
    x, = [np.array(r['field']).view(complex) for r in data if
          r['name']=='both' and r['method']=='surface' and r['cells']==2400]
    r,_ = frame(np.repeat(AZ,len(EL)),np.tile(EL,len(AZ)))
    return x*np.exp(4j*np.pi*(G*1.e9/C0)*r[:,2,None]*(mm*.001))


def run(source,mm,cells,verify):
    def shifted(spec):
        return dict(spec,at_m=[-.05,*[s+.001*mm for s in spec['at_m'][1:-1]],.05])
    def function(spec):
        return lambda xyz,ghz:np.interp(xyz[:,2],spec['at_m'],spec['values'])
    mat = {k:shifted(v) for k,v in model('both').items()}
    if source=='call':
        mat = {k:function(v) for k,v in mat.items()}
    grid = box([-.05]*3,[.05]*3)
    reference = control(mm)
    kw = dict(source=source,mm=mm,cells=cells,verify=verify)
    options = dict(volume_cells=cells,verify=verify,volume_extrapolate=False,threads=1)
    start = perf_counter()
    try:
        result = solve(grid,[G],AZ,EL,blocks=SIDE,materials={'model':mat},options=options,progress=None)
    except ValueError as e:
        return report('refused',start,reason=str(e),**kw)
    elapsed = perf_counter()-start
    x = result.field.reshape(-1,4)
    metrics = score(x[:,:2],reference[:,:2])
    report('moved',start,elapsed=elapsed,details=result.diagnostics[0],field=x.view(float).tolist(),
           error=metrics,**kw)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('source',choices=['call','axis'])
    p.add_argument('mm',type=float)
    p.add_argument('--cells',type=int,default=6)
    p.add_argument('--verify',action='store_true')
    run(**vars(p.parse_args()))
