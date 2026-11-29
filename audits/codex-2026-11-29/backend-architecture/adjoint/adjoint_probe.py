"""Check fixed-receiver discrete adjoints on actual GHOST A, B and exterior rows."""
import argparse
import json
import sys
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import numpy as np
from scipy.linalg import lu_factor, lu_solve

parse = argparse.ArgumentParser(description=__doc__)
parse.add_argument('checkout', type=Path)
parse.add_argument('geometry', type=Path)
parse.add_argument('out', type=Path)
args = parse.parse_args()
args.out.mkdir(parents=True, exist_ok=False)
sys.path.insert(0, str(args.checkout.resolve() / 'tools/GHOST'))
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver
from ghost_backend.twod.assembly.kernels import farfield, incident_loads

inc = np.arange(-90., 90.) + .127
obs = np.array([-37.283, 61.329])
frequency_GHz = 2.0
snap = build_geometry_snapshot(*parse_geometry(args.geometry.read_text()))
options = dict(assembly_threads=1, blas_threads=1, mesh_strategy='global', basis_order=1,
               factorization='dense', rhs_compression='off', angle_batch_size=64)
original = solver._solve_fields
numeric = {}
report = {}

def rel(v, ref):
    return float(np.max(np.abs(v - ref)) / np.max(np.abs(ref)))

def measure(fn):
    start = perf_counter()
    value = fn()
    return value, perf_counter() - start

def inspect(mesh, matrix, k, angles, rhs_builder, diagnostics, label, **kw):
    assert kw['potential'] == 'DLP' and kw['second_potential'] == 'SLP'
    assert np.array_equal(kw['observation_angles'], obs)
    pol = label.split()[1]
    n = len(mesh.nodes)
    assert matrix.shape == (2*n, 2*n)
    # Use the actual unscaled discrete operator before DenseFactor assumes ownership.
    A = matrix.copy(order='F')
    B, build_B_s = measure(lambda: rhs_builder(angles))
    def build_rows():
        u, dn = incident_loads(mesh, k, obs, retain_projection=False)
        L = np.zeros((len(obs),2*n), complex)
        L[:,:n] = (dn + 1j*k*u).T
        return L
    L, build_L_s = measure(build_rows)
    # A nodal-column oracle checks ordering, DLP sign, SLP coefficient, unused block.
    rng = np.random.default_rng(798)
    test = rng.normal(size=(2*n,7)) + 1j*rng.normal(size=(2*n,7))
    exact_test_projection = (farfield(mesh,test[:n],k,obs,'DLP',projection='grid')
                             + farfield(mesh,1j*k*test[:n],k,obs,'SLP',projection='grid'))
    proj_err = rel((L @ test).T, exact_test_projection)
    factors, factor_s = measure(lambda: lu_factor(A,check_finite=False))
    def primal():
        return (L @ lu_solve(factors,B,check_finite=False)).T
    def dual():
        y = lu_solve(factors,L.conj().T,trans=2,check_finite=False)
        return (y.conj().T @ B).T, y
    # Alternate order across three repetitions, using the same physical SciPy LU.
    timings = {'primal_apply_s': [], 'dual_apply_s': []}
    for run in range(3):
        methods = [('primal_apply_s',primal),('dual_apply_s',dual)]
        for name, fn in methods[::1 if run%2==0 else -1]:
            value, seconds = measure(fn)
            timings[name].append(seconds)
            if name == 'primal_apply_s':
                direct_probe = value
            else:
                dual_probe, y = value
    adjoint_res = np.linalg.norm(A.conj().T @ y - L.conj().T,axis=0)/np.linalg.norm(L,axis=1)
    # A dual residual is an actual residual of the transposed system only.
    native = original(mesh,matrix,k,angles,rhs_builder,diagnostics,label,**kw)
    assert rel(dual_probe,native[1]) < 1e-10
    assert proj_err < 1e-12
    report[pol] = dict(unknowns=len(A), receiver_rows=2, incident_columns=len(angles),
                       rows_vs_native_projection=proj_err,
                       dual_vs_native=rel(dual_probe,native[1]),
                       primal_vs_native=rel(direct_probe,native[1]),
                       adjoint_relative_residual=adjoint_res.tolist(),
                       native_primal_residual=float(native[2]),
                       wrong_conjugation_error=rel((y.T @ B).T,native[1]),
                       build_B_s=build_B_s,build_L_s=build_L_s,
                       common_lu_s=factor_s,apply_samples=timings)
    numeric[pol+'_adjoint'] = dual_probe
    numeric[pol+'_primal'] = direct_probe
    numeric[pol+'_native'] = native[1]
    return native

with cpu_allocation_scope(1), patch.object(solver,'_solve_fields',inspect):
    result = solver.solve_bistatic_rcs_2d(snap,[frequency_GHz],inc.tolist(),obs.tolist(),
        geometry_units='meters',strict_quality_gate=True,compute_condition_number=True,
        execution_options=options)
assert result['metadata']['quality_gate']['passed']
assert set(report)=={'TE','TM'}
for pol, chan in [('TE','VV'), ('TM','HH')]:
    rows = {(r['theta_inc_deg'],r['theta_scat_deg']):complex(r['rcs_amp_real'],r['rcs_amp_imag'])
            for r in result['co_solved_samples'][chan]}
    raw_output = np.array([[rows[a,b] for b in obs] for a in inc])
    assert rel(numeric[pol+'_native'], raw_output) == 0
np.savez_compressed(args.out/'fields.npz',incidence=inc,receivers=obs,**numeric)
(args.out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
