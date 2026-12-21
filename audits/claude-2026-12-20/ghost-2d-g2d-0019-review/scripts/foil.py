"""Airfoil coefficient-versus-field check on unmodified main (research only). foil.py TREE KITSRC OUTDIR MODE(capture|direct) ; env FREQ
capture: automatic solve at 12 GiB, save delivered solution batches. direct: dense LU, direct RHS; compares the saved batches."""
import sys, os, json, time, resource, glob
tree, kit, out, mode = sys.argv[1:5]
sys.path[:0] = [tree, kit]; os.environ['G'] = tree; os.environ['GHOST_2D_MIRROR_LU'] = '0'
import numpy as np
from run import setup, solver, execution_scope, automatic_options, compact_samples
from ghost_backend.linalg import sweep
freq = float(os.environ.get('FREQ', '4')); tag = 'foil%g' % freq; rows = []
osolve = sweep.solve
def hook(fac, rhs, *a, **k):
    i = len(rows); x = osolve(fac, rhs, *a, **k)
    if mode == 'capture': np.save(f'{out}/x-{tag}-{i}.npy', x); rows.append(list(rhs.shape))
    else:
        c = np.load(f'{out}/x-{tag}-{i}.npy'); r = rhs-fac.a@c; p, e = fac.backward_errors_by_column(c, rhs, r); d = c-x; fix = osolve(fac, r, *a, **k)
        nx = np.linalg.norm(x, axis=0); rel = np.linalg.norm(d, axis=0)/nx; j = int(rel.argmax())
        rows.append(dict(shape=list(rhs.shape), physical=float(p.max()), equilibrated=float(e.max()), coef_max=float(rel.max()), coef_at=j, coef_median=float(np.median(rel)),
                         identity=float((np.linalg.norm(d+fix, axis=0)/np.linalg.norm(d, axis=0)).max()), x_norm=float(nx[j]), b_norm=float(np.linalg.norm(rhs[:, j]))))
    return x
sweep.solve = hook
s, d, u = setup('foil')
cfg = dict(automatic_options(12. if mode == 'capture' else 13.), assembly_threads=4, blas_threads=4, basis_order=1, mesh_strategy='global', angle_batch_size=256)
cfg.update(dict(factorization='automatic', rhs_compression='auto') if mode == 'capture' else dict(factorization='dense', rhs_compression='off', dense_residual_storage=os.environ.get('STORE', 'memory')))
t = time.perf_counter()
with execution_scope(cfg, limit_blas=True), compact_samples():
    r = solver(s, [freq], list(range(361)), geometry_units=u, material_base_dir=d, strict_quality_gate=mode == 'capture', compute_condition_number=True)
m = r['metadata']; F = np.zeros((361, 2), complex)
for v in r['samples']: F[int(v['theta_inc_deg']), ('VV', 'HH').index(v['polarization'])] = complex(v['rcs_amp_real'], v['rcs_amp_imag'])
np.save(f'{out}/f-{tag}-{mode}.npy', F); res = dict(freq=freq, mode=mode, backend=m['linear_backend'], n=m['dense_largest_system'], cond=m['condition_est_max'], gate=bool(m['quality_gate']['passed']), batches=rows,
                                                    seconds=time.perf_counter()-t, peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
if mode == 'direct':
    H = np.load(f'{out}/f-{tag}-capture.npy'); e = abs(H-F)/abs(F).max(0); res['field'] = dict(VV=float(e[:, 0].max()), HH=float(e[:, 1].max()), VV_at=int(e[:, 0].argmax()), HH_at=int(e[:, 1].argmax()))
print(json.dumps(res), flush=True)
