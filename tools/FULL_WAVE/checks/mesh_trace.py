"""Localize release grid portability differences without assembling matrices."""
from argparse import ArgumentParser
from contextlib import ExitStack
import hashlib
import json
import platform
from unittest.mock import patch

import numpy as np
import scipy

from fullwave import solve, remesh, solver, topology
from fullwave.files import read_surface_blocks
from .coated_suite import model
from .test_files import ROOT


def signature(m):
    # One part in 10 billion of a meter. Record connectivity separately
    # to distinguish roundoff in the surface fit from different diagonals.
    def digest(a):
        return hashlib.sha256(np.asarray(a,'<i8').tobytes()).hexdigest()[:16]
    return [len(m.faces),digest(m.faces),digest(np.rint(m.points*1.e10))]


class Order:
    """Change only how the remesher breaks ties in a control run."""
    def __getattr__(self,key):
        return getattr(np,key)

    def argsort(self,keys,**kwargs):
        kwargs.setdefault('kind','stable')
        return np.argsort(keys,**kwargs)


def trace(medium,stable=False):
    seq = []
    def wrap(fn,name):
        def observe(m,*args,**kwargs):
            if not seq:
                seq.append(['start',*signature(m)])
            res = fn(m,*args,**kwargs)
            if name in ('_collapse','_split'):
                m = res[0]
            elif name=='fit_surface':
                m = res
            sig = signature(m)
            if sig!=seq[-1][1:]:
                seq.append([name.lstrip('_'),*sig])
            return res
        return observe
    t = read_surface_blocks(ROOT/'GRIM_Backend/assembly/example/rocket.stl')[0]*(.0254*100/60)
    opts = dict(threads=4)
    if medium=='loaded':
        opts.update(quality='survey',algorithm='symmetric')
    with ExitStack() as stack:
        if stable:
            stack.enter_context(patch.object(remesh,'np',Order()))
            stack.enter_context(patch.object(topology,'np',Order()))
        for name in ['_split','_collapse','_flip','_relax','fit_surface']:
            mod = solver if name=='fit_surface' else remesh
            stack.enter_context(patch.object(mod,name,wrap(getattr(mod,name),name)))
        extra = {} if medium=='pec' else model(medium)
        row, = solve(t,[1.5],np.arange(360.),plan=True,options=opts,progress=None,**extra)
    return dict(medium=medium,stable=stable,dof=row['dof'],system=platform.system(),
                numpy=np.__version__,scipy=scipy.__version__,sequence=seq)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--stable',action='store_true')
    args = p.parse_args()
    for key in ('pec','loaded'):
        print(json.dumps(trace(key,args.stable)))
