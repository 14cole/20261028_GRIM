"""Compare every angle from a volume sweep, with direct iteration and Mie controls."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np
from fullwave import solve
from fullwave.materials import C0
from orchestration.checks.full_wave import bodies
from .equations import transmission
from .metrics import report,score


def trial(method,kind,cells,count,cut):
    ka = 1.48
    eps = 2.5-.1j
    f = ka*C0/(2.e8*np.pi)
    origin = np.array([1.3,-.75,.53])
    opts = dict(threads=1,volume_cells=cells,angular_interpolation=method=='checked')
    sweep = np.arange(count)*360./count
    az,el = (sweep,[14.]) if cut=='az' else ([62.],np.linspace(-90.,90.,count))
    if kind=='sphere':
        t = bodies.ball_mesh(.1,3)
        medium = dict(eps=eps)
    else:
        t = bodies.box([-.10,-.09,-.075],[.10,.09,.075])
        medium = dict(eps=dict(diagonal=[2.35,2.03,1.92]),
                      mu=dict(axis='x',at_m=[1.20,1.40],values=[1.04,1.25]))
    Path('scratch').mkdir(exist_ok=True)
    path = Path('scratch')/f'volume-{kind}-{cells}-{count}-{cut}.npy'
    start = perf_counter()
    result = solve(t+origin,[f],az,el,materials={'a':medium},
                   blocks={'*':dict(minus='a',plus='air')},options=opts,progress=None)
    elapsed = perf_counter()-start
    d = result.diagnostics[0]
    scorecard = dict(kind=kind,method=method,cells=cells,count=count,ghz=f,cut=cut,options=opts,
                     details=d,solve_s=elapsed,reference=str(path))
    field = result.field.reshape(-1,4)
    if kind=='sphere':
        from fullwave.files import frame
        ref = .1*transmission(np.array([ka]),eps,1.,'exact')[0][0]
        phase = np.exp(2j*ka/.1*(frame(az,el)[0]@origin))
        scorecard['mie'] = score(field[:,:2],(phase*ref)[:,None])
        scorecard['cross_m'] = float(abs(field[:,2:]).max())
    if method=='direct':
        np.save(path,field)
    else:
        control = np.load(path)
        scorecard['direct'] = score(field,control)
        peak = abs(control).max()
        change = 20*np.log10(np.maximum(abs(field),1.e-15*peak)/np.maximum(abs(control),1.e-15*peak))
        scorecard['differences'] = [dict(az=float(az[i//len(el)]),el=float(el[i%len(el)]),
                     channel=('VV','HH','VH','HV')[j],signed_db=float(change[i,j]),
                     direct_m=float(abs(control[i,j])),sampled_m=float(abs(field[i,j])),
                     relative=float(abs(field[i,j]-control[i,j])/peak))
                for i,j in np.argwhere(abs(change)>1.)]
    report('volume_sweep',start,**scorecard)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('method',choices=['direct','checked'])
    p.add_argument('--kind',choices=['sphere','tensor'],default='sphere')
    p.add_argument('--cells',type=int,default=8)
    p.add_argument('--count',type=int,default=360)
    p.add_argument('--cut',choices=['az','el'],default='az')
    trial(**vars(p.parse_args()))
