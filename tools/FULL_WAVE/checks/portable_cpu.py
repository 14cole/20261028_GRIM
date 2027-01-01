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


def projected():
    from types import SimpleNamespace
    from scipy.sparse import csr_matrix
    from fullwave import orbits
    # Test both special lengths and the fallback, negative gains,
    # disjoint destination slots and the full-precision check rows.
    n = 15
    q = np.arange(n)
    mapped = np.repeat(np.arange(4),[1,2,4,8])
    p = csr_matrix(((-1.)**q,(q,mapped)),shape=(n,4))
    rows = (q*7)%n
    dest = (q*4)%n
    gains = ((-1.)**q)*(1+q%3)
    out = np.empty((n,4),np.complex64)
    probe = np.where(q%2==0,q//2,-1)
    target = SimpleNamespace(data=out,transforms=[(dest,rows,gains,probe,None)],
                             projections=[p],cfg=SimpleNamespace(symmetric=False))
    views,tests = orbits.prepare([target],n,n)
    z = np.ascontiguousarray((q[:,None]+1)*.12345+1j*(q[None,:]+.77)**2)
    for i in (0,5,10):
        orbits.evaluate(views,n,n,z[i:i+5],i,3,1,None)
    expected = gains[:,None]*(z[rows]@p)
    np.testing.assert_array_equal(out[dest],expected.astype(np.complex64))
    (owner,active,exact), = tests
    assert owner is target
    np.testing.assert_array_equal(active,dest[probe>=0])
    np.testing.assert_array_equal(exact,expected[probe>=0])
    return int(out.size),int(exact.size)


def check(model,expect,reference):
    start = perf_counter()
    lanes = library().fw_lanes()
    if expect and lanes!=expect:
        raise RuntimeError(f'Expected {expect} lanes, API returned {lanes}')
    entries,checks = projected()
    from .cell_measure import problem,evaluate
    tri,shape,truth,_ = problem('simplex',11)
    cell_error = float(np.max(abs(evaluate(tri,shape,0)-truth)))
    if not cell_error<2.e-12:
        raise ValueError('Cell integration on an inclined tetrahedron failed')
    from fullwave.mean_field import surface
    from .depolarization_probe import input_case
    t,n = input_case('brick',0)
    measured = surface(t,2,1,None)
    charge_error = float(np.max(abs(measured-n)))
    if not charge_error<2.e-6:
        raise ValueError('Native static integral on a rotated brick failed')
    from fullwave.volume import Convolution
    from .fft_control import Convolution as Control
    size = (5,6,7)
    rng = np.random.default_rng(313)
    points = np.argwhere(rng.random(size)>.45)
    p = rng.normal(size=(len(points),6))+1j*rng.normal(size=(len(points),6))
    v = Control(size,.38,points,True).apply(p)
    w = Convolution(size,.38,points,True).apply(p)
    fft_error = float(np.linalg.norm(v-w)/np.linalg.norm(v))
    if not fft_error<3.e-13:
        raise ValueError('The electric and magnetic FFT products failed')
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
    from .test_remainder import panels,evaluated
    from scipy.sparse import eye
    q = Operator(panels(1.e-5),eye(12),.8,both=True,eps=2.35-.23j,mu=1.2-.03j)
    def limit(t):
        return evaluated(q,t,True)[:6,6:]/t**2
    curl = 2*limit(1.e-6)-limit(2.e-6)
    curl_error = float(np.linalg.norm(limit(1.e-12)-curl)/np.linalg.norm(curl))
    if not curl_error<2.e-9:
        raise ValueError("Static-free material curl lost its quadratic limit")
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
           relative_residual=residual,field_change=change,entries=entries,checks=checks,
           cell_error=cell_error,fft_error=fft_error,curl_error=curl_error,charge_error=charge_error)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('model',default='native',nargs='?')
    p.add_argument('--expect',type=int)
    p.add_argument('--reference',type=Path,default=Path('scratch/cpu-field.npy'))
    check(**vars(p.parse_args()))
