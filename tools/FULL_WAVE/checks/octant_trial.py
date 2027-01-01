"""Paired Cartesian products with full, reflected and trigonometric spectra."""
from argparse import ArgumentParser
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import solve,volume
from .compact_fft import Compact,Expanded
from .fft_panel import GRIDS
from .fft_trial import target
from .metrics import report,score,peak_mib
from .octant_control import Convolution as Full
from .prism_sweeps import pack

CLASSES = dict(full=Full,reflect=Expanded,trig=Compact)
GRIDS = dict(GRIDS,tiny=(1,2,3),grid=(50,52,47),wide=(65,37,22))


def panel(name,kind,cycles,release):
    start = perf_counter()
    shape = GRIDS[name]
    rng = np.random.default_rng(135)
    xyz = np.argwhere(rng.uniform(size=shape)<.64)
    kd = min(.48,4.1/max(shape))
    magnetic = kind=='both'
    size = (len(xyz),6 if magnetic else 3)
    ops = {}
    logs = {}
    classes = dict(CLASSES)
    if release:
        classes = dict(full=Full,release=volume.Convolution)
    for tag,cls in classes.items():
        wall,cpu = perf_counter(),process_time()
        x = cls(shape,kd,xyz,magnetic)
        ops[tag] = x
        logs[tag] = dict(setup_s=perf_counter()-wall,setup_cpu=process_time()-cpu,
                         stored=x.spectrum.nbytes,error=0.,wall=[],cpu=[])
    for j in range(-1,cycles):
        q = rng.normal(size=size)+1j*rng.normal(size=size)
        truth = ops['full'].apply(q)
        den = np.linalg.norm(truth)
        order = rng.permutation(list(ops)) if j<0 or j%2==0 else order[::-1]
        for tag in order:
            wall,cpu = perf_counter(),process_time()
            y = ops[tag].apply(q)
            elapsed,time = perf_counter()-wall,process_time()-cpu
            err = float(np.linalg.norm(y-truth)/den)
            if not err<3.e-13:
                raise ValueError(f'{tag} changed a product by {err:.6g}')
            d = logs[tag]
            d['error'] = max(d['error'],err)
            if j>=0:
                d['wall'].append(elapsed)
                d['cpu'].append(time)
    report('octant_panel',start,name=name,shape=shape,padded=ops['full'].shape,profile=kind,
           kd=kd,count=len(xyz),cycles=cycles,detail=logs)


def run(profile,grid,count,ka,mode):
    args,truth = target(profile,count,ka)
    cfg = dict(threads=1,volume_cells=grid,angular_interpolation=False,symmetry=False)
    cls = CLASSES.get(mode,volume.Convolution)
    start,cpu = perf_counter(),process_time()
    with patch.object(volume,'Convolution',cls):
        out = solve(**args,options=cfg)
    wall,ticks = perf_counter()-start,process_time()-cpu
    field = out.field.reshape(-1,4)
    errors = score(field[:,:2],truth)
    report('octant_trial',start,profile=profile,mode=mode,cells=grid,count=count,ka=ka,
           options=cfg,ghz=args['frequencies'][0],detail=out.diagnostics[0],wall=wall,cpu_s=ticks,
           co=errors,cross=float(abs(field[:,2:]).max()),values=pack(field),series=pack(truth.copy()))


if __name__=='__main__':
    p = ArgumentParser()
    modes = p.add_subparsers(dest='job',required=True)
    q = modes.add_parser('panel')
    q.add_argument('name',choices=GRIDS)
    q.add_argument('kind',choices=('electric','both'))
    q.add_argument('--cycles',type=int,default=8)
    q.add_argument('--release',action='store_true')
    q = modes.add_parser('solve')
    q.add_argument('profile',choices=('electric','radial'))
    q.add_argument('grid',type=int)
    q.add_argument('mode',choices=[*CLASSES,'release'])
    q.add_argument('--count',type=int,default=3)
    q.add_argument('--ka',type=float,default=1.48)
    opts = vars(p.parse_args())
    job = opts.pop('job')
    (panel if job=='panel' else run)(**opts)
