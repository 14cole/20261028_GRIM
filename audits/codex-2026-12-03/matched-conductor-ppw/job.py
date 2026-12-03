"""One fresh product survey; all fields saved in the requested local working directory."""
from pathlib import Path
import json
import resource
import sys

import numpy as np

repo, geo, mode, out = sys.argv[1:]
sys.path.insert(0, str(Path(repo).resolve()/'tools/GHOST'))
from ghost_backend.execution.options import EFFICIENT_DEFAULTS, cpu_allocation_scope, execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.assembly.native import far, near, table
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey

native = {k:f() is not None for k,f in [('far',far.library), ('near',near._dll), ('table',table.library)]}
assert all(native.values()), native
snap, base = load_geometry_snapshot(geo, {})
settings = dict(EFFICIENT_DEFAULTS, factorization=mode, mesh_strategy='global', mesh_grading=False,
                basis_order=1, assembly_threads=2, blas_threads=2)
angles = np.arange(0.,360.,2.)
with cpu_allocation_scope(2), execution_scope(settings, limit_blas=True), compact_samples():
    result = solve_monostatic_rcs_2d_survey(snap, [12.0], angles.tolist(), geometry_units='meters', material_base_dir=base)
meta = result['metadata']
fields = {}
for k, source in [('TE','VV'), ('TM','HH')]:
    samples = result['co_solved_samples'][source]
    fields[k] = np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in samples])
    assert np.array_equal(angles, [r['theta_inc_deg'] for r in samples])
    assert np.isfinite(fields[k]).all()
prefix=Path(out)
np.savez_compressed(prefix.with_suffix('.npz'),**fields)
stage_teams=sorted({p['num_threads'] for entry in meta.get('linear_algebra_execution',[]) for p in entry.get('pools',[]) if 'num_threads' in p})
status=dict(solver=meta['linear_backend'], passed=bool(meta['quality_gate']['passed']),
            panels=meta['panel_count'], n=meta['dense_largest_system'], angles=len(angles), native=native,
            assembly_threads=meta['execution_threads']['assembly'],blas_threads=stage_teams,
            residual=meta['residual_norm_max'], max_condition=meta['condition_est_max'],
            peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
prefix.with_suffix('.json').write_text(json.dumps(status,indent=2))
assert status['passed'] and status['n']==status['panels']==6000
assert status['solver']=={'dense':'cpu','compressed':'cpu_hmatrix'}[mode]
assert status['assembly_threads']==2 and stage_teams==[2], status
