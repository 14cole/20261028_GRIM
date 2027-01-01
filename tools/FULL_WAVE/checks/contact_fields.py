"""Test whether recovering the right area and volume suffices for the same solve."""
from argparse import ArgumentParser
from itertools import product
from time import perf_counter

import numpy as np

from .nonmatching import build,MODES
from .ordering import field
from .metrics import report
from fullwave.topology import prepare_pec
from fullwave.refinement import surface_resolution


TAGS = ['buried','edge-union','edge-touch','corner-union','duplicate-side','stair','notch','three-at-line']


def run(tag,seed,mode):
    t,b,_ = build(tag,mode,seed)
    skin = prepare_pec(t,b)
    skin.block.fill(0)
    initial = surface_resolution(skin)
    info = dict(name=tag,mode=mode,seed=seed,initial=initial,ghz=.83,minimum=320)
    tic = perf_counter()
    try:
        result = field(t,b)
    except ValueError as exc:
        return report('refused',tic,reason=str(exc),**info)
    d, = result.diagnostics
    info.update(dof=d['dof'],alerts=d['alerts'],notes=d['notes'],sectors=d['sectors'],
                axes=d.get('working_axes'),origin=d.get('working_origin_m'),
                field=result.field.reshape(-1,4).view(float).tolist())
    report('fields',tic,**info)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--names',nargs='+',default=TAGS,choices=TAGS)
    p.add_argument('--seeds',nargs='+',type=int,default=[209,211])
    args = p.parse_args()
    for item in product(args.names,args.seeds,MODES):
        run(*item)
