"""End-to-end, per-platform check of a full monostatic grid and its GRIM file."""
from __future__ import annotations
from argparse import ArgumentParser
from contextlib import nullcontext
from pathlib import Path
import os
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from fullwave import solve
from fullwave.files import read_surface_blocks
from .coated_suite import model
from .metrics import report,score
from .test_files import ROOT


def regression(medium,control=False,legacy=False,save=None):
    sys.path[:0] = [str(ROOT), str(ROOT/'tools/GHOST')]
    from GRIM_Backend.datasets.grid import RcsGrid
    from .matched_report import restore
    from .large_pec import load
    from .mesh_trace import order
    threads = 1 if control else 4
    for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
        if os.environ.get(key)!=str(threads):
            raise ValueError(f'Run the release regression with {key}={threads}')
    previous = (restore()[1.5,'fins'] if medium=='pec'
                else load('loaded-dense-rocket-1.5','cut_fields.csv'))
    gold = previous if control or legacy else load(medium,'release_controls.csv')
    src = ROOT/'GRIM_Backend/assembly/example/rocket.stl'
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        opts = dict(threads=threads)
        if medium=='loaded':
            opts.update(algorithm='symmetric',quality='survey',pack_scratch=True,
                        scratch_dir=temp,cache_waves=True)
        if control:
            opts = dict(algorithm='dense',precision='double',threads=threads,compress_rhs=False,
                        quality=opts.get('quality','standard'),angular_interpolation=False)
        extra = {} if medium=='pec' else model(medium)
        start = perf_counter()
        t = read_surface_blocks(src)[0]*(.0254*100/60)
        with order(False) if legacy else nullcontext():
            out = solve(t,[1.5],np.arange(360.),options=opts,progress=None,**extra)
        solve_s = perf_counter()-start
        d, = out.diagnostics
        if list(folder.iterdir()):
            raise AssertionError('Solver left a work file in the temporary folder')
        file = folder/'complete.grim'
        out.save(file)
        g = RcsGrid.load(str(file))
        np.testing.assert_array_equal(g.polarizations,['VV','HH','VH','HV'])
        np.testing.assert_array_equal(g._complex,out.field)
        np.testing.assert_allclose(g.rcs_power,out.sigma,rtol=1.e-12,atol=1.e-25)
        if g._storage_domain!='raw_field' or g._complex.shape!=(360,1,1,4):
            raise AssertionError('Bad .grim storage geometry')
        x = g._complex[:,0,0]
        delta = score(x[:,:2],gold[:,:2])
        cross = float(abs(x[:,2:]).max())
        if np.max(abs(gold[:,2:]))>1.e-10 or cross>1.e-10:
            raise AssertionError('Unexpected cross-polar response in a mirror plane')
        # This controls changes from the same mesh only. A successful
        # result does not guarantee that the discretization is accurate.
        if d['relative_residual']>5.e-5:
            raise AssertionError("Failed linear residual in platform check")
        if not (control or legacy) and (delta['relative_complex_peak']>5.e-5 or
                delta['worst_dB']>.04 or delta['weak_worst_dB']>.2):
            raise AssertionError(f'Change from the archived 1.5 GHz grid. {delta}')
        if save:
            Path(save).parent.mkdir(parents=True,exist_ok=True)
            np.save(save,x)
        report('platform',start,medium=medium,dof=d['dof'],method=d['algorithm'],
               solve_s=solve_s,cross_m=cross,residual=d['relative_residual'],
               control=control,legacy=legacy,save=save,alerts=d['alerts'],
               historical=score(x[:,:2],previous[:,:2]),**delta)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('medium',choices=['pec','loaded'])
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--control',action='store_true',help='Collect a direct double-precision control')
    mode.add_argument('--legacy',action='store_true',help='Reproduce historical processor-dependent ties')
    p.add_argument('--save')
    regression(**vars(p.parse_args()))
