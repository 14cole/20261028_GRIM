"""Compare directly solved and interpolated sweeps with an independent series."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np
from fullwave import solve
from orchestration.checks.full_wave import bodies
from .metrics import report,score


def trial(tag,reference,minimum,threads,tolerance,count,start,stop):
    shape = bodies.ball_mesh(.1,3)
    f = np.linspace(start,stop,count)
    az = np.arange(0.,180.,15.)
    el = [-36.,0.,27.]
    truth = np.array([bodies.ball_field(.1,g) for g in f])[None,None,:,None]
    opts = dict(minimum=minimum,threads=threads,frequency_tolerance=tolerance)
    file = Path('scratch')/f'frequency-{tag}.npy'
    file.parent.mkdir(exist_ok=True)
    tic = perf_counter()
    result = solve(shape,f,az,el,options=opts,progress=None)
    wall = perf_counter()-tic
    direct = [d for d in result.diagnostics if d['algorithm']!='interpolated']
    detail = dict(tag=tag,options=opts,ghz=[start,stop],count=count,wall_s=wall,
                  direct=len(direct),interpolated=count-len(direct),save=str(file),
                  checks=result.diagnostics[0].get('frequency_check'),
                  dofs=sorted({d['dof'] for d in direct}),
                  warnings=sum(bool(d['alerts']) for d in direct),
                  cached=sum(bool(d.get('mesh_reused')) for d in direct),
                  meshing=sum(d['mesh_seconds'] for d in direct),
                  solve=sum(d['seconds'] for d in direct))
    if reference:
        control = np.load(Path('scratch')/f'frequency-{reference}.npy')
        detail['versus_direct'] = score(result.field[...,:2],control[...,:2])
        detail['all_complex_peak'] = float(abs(result.field-control).max()/abs(control).max())
    report('frequency',tic,**detail,**score(result.field[...,:2],truth))
    np.save(file,result.field)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--reference')
    p.add_argument('--minimum',type=int,default=420)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--tolerance',type=float)
    p.add_argument('--count',type=int,default=65)
    p.add_argument('--start',type=float,default=.66)
    p.add_argument('--stop',type=float,default=.81)
    trial(**vars(p.parse_args()))
