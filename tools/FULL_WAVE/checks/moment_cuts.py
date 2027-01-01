"""Predict currents at new angles using independent directions of the incident field."""
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import volume,solve
from .metrics import report
from .volume_cuts import job,ANGLE,NF,R,C0
from .volume_series import capture

# Geometry, k0 a, count along widest side (0 = automatic), look count, frequency count
CASES = {
    'coarse': ('tilted',2.e-8,4.e-8,10,360,24),
    'auto': ('tilted',2.e-8,4.e-8,0,360,24),
    'turn': ('mapped',.2,.025,8,720,6),
    'small': ('sphere',.026,.145,8,1440,6),
    'outer': ('sphere',1.1,1.61,8,360,6),
}
TRIAL = ('plain','seed','basis','once')


def prepare(name):
    source,a,b,n,looks,nf = CASES[name]
    c = job(source)
    if n:
        c['options']['volume_cells'] = n
    else:
        c['options'].pop('volume_cells')
    c['azimuths'] = np.arange(looks)*360./looks
    c['frequencies'] = np.linspace(a,b,nf)*C0/(2*np.pi*R*1.e9)
    return c


def run(name,mode,trial=None):
    c = prepare(name)
    if mode=='without':
        c['options']['volume_basis'] = False
    if mode=='stride':
        c['options']['volume_images'] = False
    history = {}
    with ExitStack() as stack:
        if trial is not None:
            stack.enter_context(patch.object(volume,'_fields',trial(mode,volume._fields,history)))
        if mode in ('seed','basis','once'):
            from .moment_trial import attempt,one_image
            f = attempt(mode,volume._fields,history)
            if mode=='once':
                f = one_image(f,history)
            stack.enter_context(patch.object(volume,'_fields',f))
        stack.enter_context(patch.object(volume.Convolution,'apply',
                                        capture('product',volume.Convolution.apply,history)))
        start,cpu = perf_counter(),process_time()
        out = solve(**c)
        wall,cpu_s = perf_counter()-start,process_time()-cpu
    data = dict(result=out.field[:,0])
    if out.change_field is not None:
        fine,coarse = out.comparison()
        data.update(fine=fine[:,0],base=coarse[:,0])
    assert all(np.isfinite(v).all() and v.shape==(*CASES[name][-2:],4) for v in data.values())
    file = f'moment_{name}_{mode}.npz'
    np.savez(Path('scratch')/file,**data)
    report('moment_cuts',start,name=name,mode=mode,file=file,profile=history,
           wall=wall,cpu_s=cpu_s,details=out.diagnostics)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('mode',choices=TRIAL+('release','without','stride','transfer','ending'))
    run(**vars(p.parse_args()))
