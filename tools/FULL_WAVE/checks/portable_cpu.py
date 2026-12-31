"""Smoke test the actual CPU and OS dispatch, including under qemu-x86_64."""
from argparse import ArgumentParser
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from scipy.sparse import vstack

from fullwave import solve
from fullwave.assembly import Operator,fluxes
from fullwave.boundary import opaque_maps
from fullwave.native import library
from fullwave.topology import prepare_pec
from orchestration.checks.full_wave.bodies import box,ball_mesh
from .metrics import report


def check(model,expect,reference):
    start = perf_counter()
    lanes = library().fw_lanes()
    if expect and lanes!=expect:
        raise RuntimeError(f'Expected {expect} lanes, API returned {lanes}')
    # Eight or more consecutive sources outside the near region.
    t = box([0.,0.,0.],[.012,.009,.016])
    m = prepare_pec(np.concatenate([t,t+[.135,.08,.13],t+[.26,-.2,.007]]))
    j=fluxes(m)[0]
    a,b,_ = opaque_maps(j,np.ones(len(m.faces)))
    cases = []
    for high in [False,True]:
        for both in [False,True]:
            op = (Operator(m,vstack([a,b]),22.,both=True,eps=3.28-.3j,mu=1.1-.5j,high=high)
                  if both else Operator(m,j,22.,share=.03,high=high))
            rows = np.arange(8)
            if both:
                rows = np.r_[rows,rows+j.shape[1]]
            # Exercise the widest supported variant under the real
            # processor dispatcher, even on a high-order pilot build.
            op.par[11] = 4.
            fast = op.submatrix(rows,threads=1)
            op.par[11] = 0.
            scalar = op.submatrix(rows,threads=1)
            cases.append(float(np.linalg.norm(fast-scalar)/np.linalg.norm(scalar)))
    if max(cases)>5.e-13:
        raise ValueError("Vector output disagrees with the scalar integrals")
    settings = dict(threads=1,minimum=72,quality='standard',fit=False)
    sphere = ball_mesh(.075,1)
    out = solve(sphere,[.69],[14.,67.,119.],[13.],options=settings,progress=None)
    residual = out.diagnostics[0]['relative_residual']
    if not np.isfinite(out.field).all() or not np.max(abs(out.field))>0. or residual>1.e-8:
        raise ValueError("Unexpected field or linear residual in the full solve")
    if model=='native':
        reference.parent.mkdir(parents=True,exist_ok=True)
        np.save(reference,out.field)
    ref = np.load(reference)
    change = float(np.max(abs(out.field-ref))/np.max(abs(ref)))
    if change>2.e-9:
        raise ValueError(f'Dispatch changed the full field by {change:.5g} times peak')
    report('portable',start,model=model,lanes=lanes,python='.'.join(map(str,sys.version_info[:3])),
           dof=out.diagnostics[0]['dof'],native_threads=1,relative_frobenius=cases,
           relative_residual=residual,field_change=change)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('model',default='native',nargs='?')
    p.add_argument('--expect',type=int)
    p.add_argument('--reference',type=Path,default=Path('scratch/cpu-field.npy'))
    check(**vars(p.parse_args()))
