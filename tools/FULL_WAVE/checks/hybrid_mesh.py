"""Vary only conductor resolution in a fixed, coarse magnetic sphere shell."""
from time import perf_counter
import sys
import numpy as np
from fullwave import solve
from .metrics import report,score
from .sweeps import exact
from orchestration.checks.full_wave.bodies import ball_mesh


def run(minimum):
    e,u = 1.65-.01j,1.19-.003j
    shell = ball_mesh(.1,2)
    opts = dict(threads=1,minimum=minimum,volume_cells=6)
    start = perf_counter()
    result = solve((np.concatenate([shell,.6*shell]),np.repeat([0,1],len(shell)),('a','m')),
        [.52],[12.],[24.],blocks=dict(a=dict(minus='v',plus='air'),m=dict(minus='pec',plus='v')),
        materials=dict(v=dict(eps=e,mu=u)),options=opts,progress=None)
    d = result.diagnostics[0]
    ref = exact.sphere(.06,[(.1,e,u)],.52)
    report('hybrid_mesh',start,minimum=minimum,surface=d['surface_dof'],volume=d['volume_dof'],
           spacing_ratio=d['surface_spacing_m']/d['cell_m'],residual=d['relative_residual'],
           **score(result.field.ravel()[:2],ref))


if __name__=='__main__':
    from .hybrid_stages import variant
    with variant('slab'):
        run(int(sys.argv[1]))
