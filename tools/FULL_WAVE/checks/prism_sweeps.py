"""Full meshing and solution with transverse edges left in the sparse Maxwell load."""
from argparse import ArgumentParser
from contextlib import nullcontext
from unittest.mock import patch
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from fullwave import solve,Options
from orchestration.checks.full_wave.bodies import ball_mesh,turned
from .baseline import fixture
from .coated_suite import model
from .large_pec import load
from .mesh_trace import order
from .metrics import report,score
from .prism_cases import LAYER,exact
from .prism_sparse import active


def inputs(name,ghz,quality):
    desc = model('layer')
    if name=='rocket':
        t,az,el,_ = fixture('rocket',ghz)
        if ghz!=1.5:
            return t,az,[0.],desc,ghz,{}
        refs = dict(survey=load('layer-1.5-1280-even-768','cut_fields.csv'),
                    standard=load('standard','mesh_layer_fields.csv'),
                    closer=load('closer','mesh_layer_fields.csv'))
        return t,az,[0.],desc,ghz,{k:v[:,:2] for k,v in refs.items()}
    if name=='sphere':
        ghz = 1.5
        f = exact.sphere(.1,[(.102,*LAYER)],ghz)
        return ball_mesh(.1,3),[2.,13.,27.],np.linspace(-84.,84.,29),desc,ghz,dict(series=np.full((87,2),f))
    if name=='can':
        line = [(0.,.09),(.055,.09),(.055,-.09),(0.,-.09)]
        t = turned(line,96)[:,:,[0,2,1]]*[1.,-1.,1.]
        desc['blocks']['*']['layers'][0]['thickness_m'] = .005
        desc['materials']['outer'] = dict(eps=[2.7,-.042],mu=[1.17,-.023])
        with np.load(Path('scratch')/'ghost-layer-1.2-2.5-32.npz',allow_pickle=False) as a:
            return t,[0.],90.-a['theta'],desc,1.2,dict(ghost=a['truth'])
    raise ValueError(name)


def pack(a):
    return np.ascontiguousarray(a).view(float).tolist()


def surface_step(free,depth,name):
    """Change tangential sampling only. Leave electrical checks and memory limits intact."""
    if free is None:
        return nullcontext()
    if not depth or name!='rocket' or not .06<=free<=.24:
        raise ValueError('Free-space sizing requires a prism rocket mesh and .06 to .24 wavelengths')
    ordinary = Options.settings
    def settings(self):
        _,grade,minimum = ordinary(self)
        return float(free*np.sqrt(abs(LAYER[0]*LAYER[1]))),grade,minimum
    return patch.object(Options,'settings',settings)


def run(name,quality,depth,ghz,plan,options,stable,free):
    t,az,el,desc,ghz,refs = inputs(name,ghz,quality)
    cfg = dict(quality=quality,algorithm='symmetric',threads=4)
    if name=='rocket':
        cfg.update(miter_limit=12)
        if quality!='survey' or ghz>1.5 or depth>1:
            cfg.update(scratch_dir='scratch',scratch_gb=26.5,pack_scratch=True)
        if ghz>1.5:
            cfg.update(rank_tolerance=3.e-5,leaf_size=2048)
    cfg.update(options)
    legacy = name=='rocket' and not stable
    log = []
    args = dict(name=name,quality=quality,depth=depth,ghz=ghz,plan=plan,options=cfg,legacy=legacy,prisms=log,
                free=free)
    start = perf_counter()
    try:
        with (order(not legacy),active(depth,log) if depth else nullcontext(),
              surface_step(free,depth,name)):
            out = solve(t,[ghz],az,el,**desc,options=cfg,plan=plan)
    except ValueError as exc:
        return report('refused',start,**args,reason=str(exc))
    elapsed = perf_counter()-start
    if plan:
        return report('plan',start,**args,details=out[0])
    d = out.diagnostics[0]
    assert (len(log)>0)==bool(depth)
    x = out.field.reshape(-1,4)
    assert np.isfinite(x).all()
    scores = {key:score(x[:,:2],y) for key,y in refs.items()}
    report('sweep',start,**args,elapsed=elapsed,details=d,az=np.asarray(az).tolist(),el=np.asarray(el).tolist(),
           values=pack(x),controls={key:pack(a) for key,a in refs.items()},scores=scores,
           cross_m=float(abs(x[:,2:]).max()))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=['can','sphere','rocket'])
    p.add_argument('quality',choices=['survey','standard','fine'])
    p.add_argument('depth',type=int,choices=[0,1,2,3,4])
    p.add_argument('--ghz',type=float,default=1.5)
    p.add_argument('--free',type=float)
    p.add_argument('--plan',action='store_true')
    p.add_argument('--stable',action='store_true')
    p.add_argument('--options',type=json.loads,default={})
    run(**vars(p.parse_args()))
