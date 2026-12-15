"""Independent check of the attenuating-wavenumber fallback of direct flux in complete solves.
usage: fb61.py GHOST_ROOT GEO FREQ OUT.json [method=dense|compressed]
Runs (a) flag off, (b) flag on, (c) flag on with every kernel table fit forced to be rejected (in-memory patch), and compares fields.
Counts calls of the NumPy/SciPy fallback (direct_flux.smooth_numpy) and the wavenumbers it received."""
import json, os, sys, warnings
import numpy as np
root, geo, freq, out = sys.argv[1:5]; kw = dict(a.split('=', 1) for a in sys.argv[5:])
os.environ['GHOST_2D_MIRROR_LU'] = '0'; sys.path.insert(0, root)
from unittest.mock import patch
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
import ghost_backend.twod.assembly.direct_flux as flux
import tests.test_twod_direct_flux as t
kernels = t.kernels
snapshot, directory = load_geometry_snapshot(geo, {})
options = dict(basis_order=1, mesh_strategy='global', factorization=kw.get('method', 'dense'), assembly_threads=1, blas_threads=1, angle_batch_size=48, rhs_compression='auto', dense_residual_storage='memory')
calls = []
_sm = flux.smooth_numpy
def sm(k, *a, **q):
    calls.append(complex(k)); return _sm(k, *a, **q)
flux.smooth_numpy = sm
def run(flag, reject):
    os.environ['GHOST_2D_DIRECT_FLUX'] = flag; calls.clear()
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        ctx = patch.object(kernels, 'KernelTable', side_effect=kernels.Rejected('forced by the reviewer')) if reject else patch.object(os, 'environ', os.environ)
        with ctx, execution_scope(options, limit_blas=True), compact_samples():
            r = solve_monostatic_rcs_2d(snapshot, [float(freq)], np.arange(0., 360., 5.).tolist(), material_base_dir=directory, geometry_units='meters', compute_condition_number=False, strict_quality_gate=False)
    f = np.array([complex(x['rcs_amp_real'], x['rcs_amp_imag']) for x in r['samples']])
    ks = sorted({(round(c.real, 6), round(c.imag, 6)) for c in calls})
    return f, dict(fallback_calls=len(calls), fallback_wavenumbers=ks, backend=r['metadata'].get('linear_backend'), dofs=r['metadata'].get('dense_largest_system'))
rel = lambda a, b: float(np.max(abs(a-b))/np.max(abs(b)))
off, i0 = run('0', False); on, i1 = run('1', False); rej, i2 = run('1', True); rejoff, i3 = run('0', True)
rep = dict(geo=os.path.basename(geo), freq=freq, method=options['factorization'], off=i0, on=i1, on_tables_rejected=i2, off_tables_rejected=i3,
           on_vs_off=rel(on, off), rejected_vs_on=rel(rej, on), rejected_vs_off=rel(rej, off), off_rejected_vs_off=rel(rejoff, off))
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps(rep))
