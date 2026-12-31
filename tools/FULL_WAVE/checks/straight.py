"""Redundant meridian rings on CAD models with unchanged polygonal surfaces."""
from __future__ import annotations
from argparse import ArgumentParser
from contextlib import nullcontext
from pathlib import Path
from time import perf_counter,process_time
from unittest.mock import patch
import math

import numpy as np

from fullwave import cyclic,solve
from orchestration.checks.full_wave import bodies
from .rim_compete import TARGETS,cache
from .rim_cases import THETA,SIDES,profile
from .coated_suite import model
from .metrics import report,score


def body(key,spacing):
    pts = np.array(profile(TARGETS[key][0]))
    if spacing>0.:
        dense = []
        for x,y in zip(pts,pts[1:]):
            count = max(1,math.ceil(np.linalg.norm(y-x)/spacing))
            dense.append(np.linspace(x,y,count,endpoint=False))
        pts = np.vstack([*dense,pts[-1]])
    t = bodies.turned(pts,SIDES)[:,:,[0,2,1]]*[1.,-1.,1.]
    return t,len(pts)-1


def run(key,spacing,method,plan):
    t,count = body(key,spacing)
    name,kind,g,_ = TARGETS[key]
    extra = {} if kind=='pec' else model(kind)
    with np.load(cache(key,'reference'),allow_pickle=False) as f:
        truth = f['field']
        np.testing.assert_array_equal(f['theta'],THETA)
    settings = dict(key=key,kind=kind,method=method,ghz=g,spacing=spacing,
                    strips=count,triangles=len(t),sides=SIDES)
    # The former prototype is now the public path. Raw reproduces
    # the original oversampled meridian without changing h or grading.
    option = (patch.object(cyclic,'reduce_lines',lambda p,h,cancel:(p,{}))
              if method=='raw' else nullcontext())
    start,cpu = perf_counter(),process_time()
    try:
        with option:
            out = solve(t,[g],[0.],90.-THETA,**extra,plan=plan,
                        options=dict(algorithm='cyclic',threads=4))
    except ValueError as reason:
        return report('refused',start,**settings,reason=str(reason))
    if plan:
        return report('plan',start,**settings,details=out[0])
    wall,ticks = perf_counter()-start,process_time()-cpu
    field = out.field[0,:,0]
    path = Path('scratch')/f'straight-{key}-{spacing:g}-{method}.npy'
    np.save(path,field)
    report('straight',start,**settings,details=out.diagnostics[0],
           wall_s=wall,cpu_s=ticks,save=str(path),**score(field[:,:2],truth))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('key',choices=TARGETS)
    p.add_argument('spacing',type=float,help='Input axial or radial sampling target in meters')
    p.add_argument('method',choices=['raw','trial','public'])
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
