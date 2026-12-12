"""Fault injection: corrupt one compressed far block after assembly and see whether the solve is accepted.
usage: inject.py ROOT GEO FREQ UNITS REF.npz EPS MODE   (MODE: nonsample | all | onerow)"""
import sys, os, json
import numpy as np
root, geo, freq, units, ref, eps, mode = sys.argv[1:8]
eps = float(eps)
os.environ['GHOST_2D_MIRROR_LU'] = '0'
sys.path.insert(0, root); sys.path.insert(0, os.path.dirname(__file__))
import ghost_backend.compressed.hmatrix as hm
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
original = hm._assemble
log = []
def corrupted(oracle, targets):
    original(oracle, targets)
    for target in targets:
        if not target.far: continue
        row = max(target.far, key=lambda r: (r.stop - r.start)*r.u.shape[1])
        positions = np.arange(row.start, row.stop)
        sample = np.isin(positions, target.sample_rows)
        pick = ~sample if mode in ('nonsample', 'onerow') else np.ones(len(positions), bool)
        local = np.flatnonzero(pick)
        if mode == 'onerow': local = local[len(local)//3:len(local)//3 + 1]
        row.u[local] *= (1 + eps)
        log.append(dict(block_rows=int(row.stop-row.start), block_cols=int(len(row.columns)), rank=int(row.u.shape[1]),
                        corrupted_rows=int(len(local)), sample_rows_in_block=int(sample.sum()), n=int(target.n)))
hm._assemble = corrupted
snapshot, directory = load_geometry_snapshot(geo, {})
angles = np.arange(0., 360., 5.).tolist()
opts = dict(basis_order=1, mesh_strategy='global', factorization='compressed', assembly_threads=1, blas_threads=1,
            angle_batch_size=48, rhs_compression='auto', dense_residual_storage='memory')
out = dict(eps=eps, mode=mode)
try:
    with execution_scope(opts, limit_blas=True), compact_samples():
        result = solve_monostatic_rcs_2d(snapshot, [float(freq)], angles, material_base_dir=directory, geometry_units=units,
                                         compute_condition_number=True, strict_quality_gate=True)
    meta = result['metadata']; s = result['samples']
    pol = np.array([r['polarization'] for r in s]); f = np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in s])
    d = np.load(ref); rf = d['num'][:, 3] + 1j*d['num'][:, 4]
    assert np.array_equal(pol, d['pol'])
    cf = meta.get('compressed_factors') or []
    out.update(accepted=True, gate=meta['quality_gate']['passed'], backend=meta['linear_backend'], residual=meta['residual_norm_max'],
               sampled_backward=[c.get('max_sampled_backward_error') for c in cf],
               tightened=[c.get('tightened_operator_tolerance') for c in cf],
               sampled_row_error=[c['compressed'].get('sampled_row_error') for c in cf],
               field_error={p: float(np.abs(f[pol == p]-rf[pol == p]).max()/np.abs(rf[pol == p]).max()) for p in ('VV', 'HH')},
               max_db_error={p: float(np.abs(20*np.log10(np.abs(f[pol == p])/np.abs(rf[pol == p]))).max()) for p in ('VV', 'HH')},
               injections=log[:2], n_injections=len(log))
except Exception as e:
    out.update(accepted=False, error='%s: %s' % (type(e).__name__, str(e)[:300]), injections=log[:2], n_injections=len(log))
print(json.dumps(out))
