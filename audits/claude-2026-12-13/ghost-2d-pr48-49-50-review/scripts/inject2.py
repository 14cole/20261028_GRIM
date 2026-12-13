"""Construction-time fault injection: corrupt rows of the largest compressed far block BEFORE the solver's own
validation runs (wraps HMatrixOperator._index, the first call after compression), then let validation, checksum,
factorisation and solve proceed normally.
usage: inject2.py ROOT GEO FREQ UNITS REF.npz EPS MODE SEED
MODE: all | noncal (all rows except the deterministic calibration rows) | k<N> (N random rows) | leaf (128 contiguous rows)"""
import sys, os, json, resource
import numpy as np
root, geo, freq, units, ref, eps, mode, seed = sys.argv[1:9]
eps = float(eps); rng = np.random.default_rng(int(seed))
os.environ['GHOST_2D_MIRROR_LU'] = '0'
sys.path.insert(0, root)
import ghost_backend.compressed.hmatrix as hm
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
original = hm.HMatrixOperator._index
log = []
def corrupted(self):
    if self.far:
        row = max(self.far, key=lambda r: (r.stop - r.start)*r.u.shape[1])
        positions = np.arange(row.start, row.stop); m = len(positions)
        cal = np.isin(positions, self.sample_rows)
        if mode == 'all': local = np.arange(m)
        elif mode == 'noncal': local = np.flatnonzero(~cal)
        elif mode == 'leaf': s = int(rng.integers(0, max(1, m-128))); local = np.arange(s, min(m, s+128))
        else: local = rng.choice(m, size=min(m, int(mode[1:])), replace=False)
        row.u[local] *= (1 + eps)
        log.append(dict(block_rows=m, cols=int(len(row.columns)), rank=int(row.u.shape[1]), corrupted=int(len(local)),
                        calibration_rows_hit=int(cal[local].sum()), n=int(self.n), tol=float(self.tolerance)))
    return original(self)
hm.HMatrixOperator._index = corrupted
snapshot, directory = load_geometry_snapshot(geo, {})
opts = dict(basis_order=1, mesh_strategy='global', factorization='compressed', assembly_threads=1, blas_threads=1,
            angle_batch_size=48, rhs_compression='auto', dense_residual_storage='memory')
out = dict(eps=eps, mode=mode, seed=int(seed))
try:
    with execution_scope(opts, limit_blas=True), compact_samples():
        result = solve_monostatic_rcs_2d(snapshot, [float(freq)], np.arange(0., 360., 5.).tolist(), material_base_dir=directory,
                                         geometry_units=units, compute_condition_number=True, strict_quality_gate=True)
    meta = result['metadata']; s = result['samples']
    pol = np.array([r['polarization'] for r in s]); f = np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in s])
    d = np.load(ref); rf = d['num'][:, 3] + 1j*d['num'][:, 4]
    cf = meta.get('compressed_factors') or []
    out.update(accepted=True, backend=meta['linear_backend'], gate=meta['quality_gate']['passed'],
               field_error=max(float(np.abs(f[pol == p]-rf[pol == p]).max()/np.abs(rf[pol == p]).max()) for p in ('VV', 'HH')),
               sampled_backward=[c.get('max_sampled_backward_error') for c in cf],
               seeds=[c['compressed'].get('validation_seed') for c in cf], builds=len(log), inj=log[:1])
except Exception as e:
    out.update(accepted=False, error='%s: %s' % (type(e).__name__, str(e)[:200]), builds=len(log), inj=log[:1])
out['peak_mib']=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
print(json.dumps(out), flush=True)
