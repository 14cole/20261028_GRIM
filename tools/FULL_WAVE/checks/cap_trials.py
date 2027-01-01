"""Physical cap over a conducting ridge with a vanishing interior edge lift."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from fullwave import solve
from .bevel_report import lookup
from .bevel_wave import surface
from .baseline import fixture
from .coated_suite import model
from .large_pec import load
from .mesh_trace import order
from .metrics import report,score
from .prism_sweeps import pack,surface_step
from .collapsed import active


def case(name,sides,ghz):
    if name=='flat':
        t,desc = surface('flat',sides,False)
        return t,[0.],np.arange(90.,-91.,-1.),desc,1.7,dict(G64=lookup('flat-G64'))
    t,az,el,_ = fixture('rocket',ghz)
    refs = {}
    if ghz==1.5:
        with Path('results/bevel_rocket.csv').open() as f:
            labels = {r[0] for r in csv.reader(f)}
        for mode in ('survey','standard','fine'):
            if mode=='fine' and 'flat-fine' not in labels:
                continue
            refs[mode] = load('flat-'+mode,'bevel_rocket.csv')[:,:2]
    return t,az,[0.],model('layer'),ghz,refs


def trial(name,quality,depth,power,sides,ghz,plan,free,options,stable):
    t,az,el,desc,ghz,refs = case(name,sides,ghz)
    cfg = dict(quality=quality,bevel_ratio=3.,threads=4,algorithm='symmetric')
    if name=='rocket':
        cfg.update(scratch_dir='scratch',scratch_gb=27.7,pack_scratch=True,
                   rank_tolerance=3.e-5 if ghz>1.5 else 1.e-5,leaf_size=2048)
    cfg.update(options)
    legacy = name=='rocket' and not stable
    log = []
    meta = dict(name=name,sides=sides,ghz=ghz,quality=quality,options=cfg,depth=depth,power=power,
                free=free,legacy=legacy,prisms=log,plan=plan)
    start = perf_counter()
    try:
        with (order(not legacy),active(depth,power,log),surface_step(free,depth,name)):
            out = solve(t,[ghz],az,el,**desc,options=cfg,plan=plan)
    except ValueError as exc:
        return report('refused',start,**meta,reason=str(exc))
    if plan:
        return report('plan',start,**meta,details=out[0])
    field = out.field.reshape(-1,4)
    assert field.shape==(len(az)*len(el),4) and np.isfinite(field).all()
    scores = {key:score(field[:,:2],y) for key,y in refs.items()}
    report('cap',start,**meta,details=out.diagnostics[0],az=np.asarray(az).tolist(),el=np.asarray(el).tolist(),
           cross_m=float(abs(field[:,2:]).max()),scores=scores,values=pack(field),
           controls={k:pack(v) for k,v in refs.items()})


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=['flat','rocket'])
    p.add_argument('quality',choices=['survey','standard','fine'])
    p.add_argument('depth',type=int,choices=range(1,5))
    p.add_argument('power',type=int,choices=range(1,13))
    p.add_argument('--sides',type=int,default=72)
    p.add_argument('--ghz',type=float,default=1.5)
    p.add_argument('--plan',action='store_true')
    p.add_argument('--stable',action='store_true')
    p.add_argument('--free',type=float)
    p.add_argument('--options',type=json.loads,default={})
    trial(**vars(p.parse_args()))
