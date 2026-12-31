"""Opposed halves of a dielectric cylinder without a conductive core.

GHOST does not accept this composition. Compare surface fields at two
orders, then use a Cartesian volume solve with its own interface treatment.
"""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np

from fullwave import solve
from .ghost_compare import mesh,misses,FREQUENCIES
from .metrics import report,score

GHZ = FREQUENCIES['partition']
THETA = np.arange(0.,181.,15.)


def field(tag):
    return Path('scratch')/f'partition-{tag}.npy'


def trial(tag,sides,cells,high,extrapolate,reference,threads):
    opts = dict(threads=threads,quality='fine' if high else 'standard')
    if cells:
        opts.update(volume_cells=cells,volume_extrapolate=extrapolate)
    obj,model = mesh('partition',sides)
    start = perf_counter()
    result = solve(obj,[GHZ],[0.],90.-THETA,options=opts,**model)
    values = result.field[0,:,0]
    data = dict(ghz=GHZ,tag=tag,sides=sides,options=opts,reference=reference,
                details=result.diagnostics[0],leakage_m=float(abs(values[:,2:]).max()))
    if reference:
        other = np.load(field(reference))
        data.update(misses=misses(values[:,:2],other[:,:2],THETA),**score(values[:,:2],other[:,:2]))
    report('partition',start,**data)
    field(tag).parent.mkdir(exist_ok=True)
    np.save(field(tag),values)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('tag')
    p.add_argument('--sides',type=int,default=72)
    p.add_argument('--cells',type=int)
    p.add_argument('--high',action='store_true')
    p.add_argument('--extrapolate',action='store_true')
    p.add_argument('--reference')
    p.add_argument('--threads',type=int,default=1)
    trial(**vars(p.parse_args()))
