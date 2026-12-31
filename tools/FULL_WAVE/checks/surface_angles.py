"""Per-channel interpolation checks for complete, irregular and bistatic cuts."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter, process_time
import numpy as np
from scipy.spatial.transform import Rotation
from fullwave import solve
from orchestration.checks.full_wave import bodies
from .metrics import report,score


def model(kind,count):
    t = bodies.box([-.122,-.096,-.055],[.122,.096,.055])
    az,el = np.arange(count)*360./count,[16.]
    extra = {}
    if kind=='asymmetric':
        # Perturb one CAD vertex to break all mirrors.
        t[(t>0).all(axis=-1)] += [.019,.024,.031]
    if kind in ('asymmetric','bistatic','loaded'):
        t = t@Rotation.from_rotvec([.34,-.22,1.1]).as_matrix().T
    if kind=='loaded':
        extra = dict(blocks={'*':dict(minus='pec',plus='air',impedance=[112.,19.])})
        az,el = [11.,73.],np.random.default_rng(43812).uniform(-90.,90.,count)
    elif kind=='bistatic':
        extra = dict(transmitter=(25.,42.))
    elif kind=='magnetic':
        extra = dict(blocks={'*':dict(minus='solid',plus='air')},
                     materials={'solid':dict(eps=2.1-.031j,mu=1.2-.01j)})
    return t+np.array([6.1,-3.2,.91]),az,el,extra


def trial(method,kind,count,minimum,algorithm):
    t,az,el,extra = model(kind,count)
    ghz = .71
    opts = dict(threads=1,minimum=minimum,quality='survey',algorithm=algorithm,
                angular_interpolation=method=='checked')
    Path('scratch').mkdir(exist_ok=True)
    path = Path('scratch')/f'surface-{kind}-{count}-{minimum}-{algorithm}.npy'
    start,cpu = perf_counter(),process_time()
    result = solve(t,[ghz],az,el,options=opts,progress=None,**extra)
    record = dict(kind=kind,method=method,count=count,ghz=ghz,options=opts,
                  details=result.diagnostics[0],solve_s=perf_counter()-start,
                  cpu_s=process_time()-cpu,reference=str(path))
    field = result.field.reshape(-1,4)
    if method=='direct':
        np.save(path,field)
    else:
        control = np.load(path)
        record['direct'] = score(field,control)
        peak = abs(control).max()
        change = 20*np.log10(np.maximum(abs(field),1.e-15*peak)/np.maximum(abs(control),1.e-15*peak))
        record['differences'] = [dict(az=float(az[i//len(el)]),el=float(el[i%len(el)]),
                     channel=('VV','HH','VH','HV')[j],signed_db=float(change[i,j]),
                     direct_m=float(abs(control[i,j])),sampled_m=float(abs(field[i,j])),
                     relative=float(abs(field[i,j]-control[i,j])/peak))
                for i,j in np.argwhere(abs(change)>1.)]
    report('surface_sweep',start,**record)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('method',choices=['direct','checked'])
    p.add_argument('kind',choices=['box','asymmetric','loaded','magnetic','bistatic'])
    p.add_argument('--count',type=int,default=1440)
    p.add_argument('--minimum',type=int,default=560)
    p.add_argument('--algorithm',default='dense')
    trial(**vars(p.parse_args()))
