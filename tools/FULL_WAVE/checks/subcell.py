"""Investigate an invisible thin material band in two nominally agreeing FFT grids."""
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

import numpy as np

from fullwave import solve,volume
from orchestration.checks.full_wave.bodies import box
from .metrics import report


HALF = .0025
RAMP = 1.e-8
MEDIA = {'electric':(2.5-.12j,1.),'magnetic':(1.,2.5-.12j),'both':(3.1-.2j,1.44-.06j)}
AZ = [0.,17.,38.,90.]
EL = [5.,21.,49.,73.]
G = .6
SIDE = {'*':dict(minus='model',plus='air')}
KNOTS = [-.05,-HALF-RAMP,-HALF,HALF,HALF+RAMP,.05]


def law(value):
    return dict(axis='z',at_m=KNOTS,values=[1.,1.,value,value,1.,1.]) if value!=1. else 1.


def model(name,source='axis',folder=None):
    def spec(key,value):
        if source=='sharp' or value==1.:
            return value
        row = law(value)
        if source=='axis':
            return row
        if source=='npz':
            p = Path(folder)/(key+'.npz')
            xy = np.array([-.05,.05])
            np.savez(p,x_m=xy,y_m=xy,z_m=KNOTS,**{key:np.tile(row['values'],(2,2,1))})
            return {'grid':str(p)}
        if source=='call':
            return lambda xyz,ghz:np.interp(xyz[:,2],KNOTS,row['values'])
        raise ValueError(source)
    return dict(zip(('eps','mu'),(spec(k,v) for k,v in zip(('eps','mu'),MEDIA[name]))))


def trial(name,method,cells,verify,source):
    if method in ('center','mean','laminate') and hasattr(volume,'subcell'):
        raise ValueError("Use revision b4f9ec2 to reproduce the center and known-fill pilots")
    z = HALF if method=='surface' else .05
    t = box([-.05,-.05,-z],[.05,.05,z])
    options = dict(threads=1)
    if method=='surface':
        source = 'sharp'
        options.update(minimum=cells,algorithm='dense',quality='fine' if cells>=2000 else 'standard')
    else:
        options.update(volume_cells=cells,volume_extrapolate=False,verify=verify)
    with ExitStack() as stack:
        root = stack.enter_context(TemporaryDirectory())
        mat = model(name,source,root)
        if method in ('mean','laminate'):
            # The pilot can use the exact fill of this particular square
            # step. It ignores both 10 nm ramps in the specified profile.
            grid = volume._grid
            delta = None
            def measure(mesh,pairs,media,ghz,root,shape,d,*rest,**kwargs):
                nonlocal delta
                delta = d
                return grid(mesh,pairs,media,ghz,root,shape,d,*rest,**kwargs)
            def known(spec,points,ghz,root,key):
                v = MEDIA[name][int(key=='mu')]
                c = points[:,2]
                h = np.maximum(0.,np.minimum(c+.5*delta,HALF)-np.maximum(c-.5*delta,-HALF))/delta
                tensor = (1.+h*(v-1.))[:,None,None]*np.eye(3,dtype=complex)
                if method=='laminate':
                    tensor[:,2,2] = 1./(1.+h*(1./v-1.))
                return tensor
            stack.enter_context(patch.object(volume,'_grid',measure))
            stack.enter_context(patch.object(volume,'properties',known))
        meta = dict(name=name,method=method,cells=cells,source=source,ghz=G,options=options)
        start = perf_counter()
        try:
            out = solve(t,[G],AZ,EL,blocks=SIDE,materials=dict(model=mat),options=options,progress=None)
        except ValueError as e:
            return report('refused',start,reason=str(e),**meta)
        elapsed = perf_counter()-start
        x = out.field.reshape(-1,4)
        report('slab',start,elapsed=elapsed,details=out.diagnostics[0],field=x.view(float).tolist(),**meta)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=MEDIA)
    p.add_argument('method',choices=('surface','center','mean','laminate','public'))
    p.add_argument('cells',type=int)
    p.add_argument('--verify',action='store_true')
    p.add_argument('--source',choices=('axis','npz','call'),default='axis')
    trial(**vars(p.parse_args()))
