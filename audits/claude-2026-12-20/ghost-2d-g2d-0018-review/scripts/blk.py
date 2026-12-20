"""Reviewer's dense-side audit on unmodified main (G2D-0015): same-mesh dense fields, full-row backward errors, and the field effect of row-restricted
residual sources obtained by direct dense solves (no transpose, no observation functional of my own).
usage: blk.py BASE_TREE CASES_DIR OUTDIR CASE THREADS name=tracefile [name=tracefile ...]
With y the delivered compressed coefficients, r = b - A y and h = b - H y (saved by the compressed process), o = r - h = (H - A) y.
Because the reported field is linear in the coefficients the product is handed, a pass whose solve returns A^-1 s makes the product itself report the
field produced by the source s.  Passes: dense (s = b); and for each trace: total (s = r), retained (s = h), operator restricted to each row block
(four passes).  Then  field_dense - field_compressed = F(total) = F(retained) + sum over blocks F(operator block)."""
import os, sys, json, hashlib
tree, casedir, out, case, T, *pairs = sys.argv[1:]; traces = dict(p.split('=', 1) for p in pairs)
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = T
os.environ['GHOST_2D_MIRROR_LU'] = '0'
import numpy as np
sys.path.insert(0, os.path.join(tree, 'tools', 'GHOST', 'scripts')); sys.path.insert(1, casedir)
import benchmark_twod_asymmetric as b
from ghost_backend.execution.options import validate_options
from ghost_backend.twod.formulations import regions
if case.startswith('circle_'):
    import shell; os.environ.update(OFFSET_TEST='1', SLIM='0'); s, d, f, u = shell.geometry(b, int(case.split('_')[1]), int(case.split('_')[2]))
else:
    import cases; s, d, f, u = cases.shape(b, case)
cfg = validate_options(dict(assembly_threads=int(T), blas_threads=int(T), basis_order=1, mesh_strategy='global', factorization='dense', angle_batch_size=256, rhs_compression='off', dense_residual_storage='auto'))
layouts = []; rm = regions.rhs_many
def cap(mesh, layout, k, angles):
    layouts.append({'%d,%s' % key: list(map(int, v)) for key, v in layout['dof_map'].items()} | {'polarization': layout['polarization'], 'ifaces': len(layout['ifaces'])}); return rm(mesh, layout, k, angles)
regions.rhs_many = cap
orig = b.sweep.solve; state = {}; audit = {}
def solve(fac, rhs, *a, **k):
    mode, name = state['mode']; i = state['i']; state['i'] += 1
    if mode == 'dense':
        if os.environ.get('AUDIT_ONLY'):      # one pass: audit every trace against the dense matrix, no source solves
            for nm, fh in state['all'].items():
                assert fh.read(32) == hashlib.sha256(rhs.tobytes()).digest(); y = np.load(fh, allow_pickle=False); h = np.load(fh, allow_pickle=False); r = rhs - fac.a @ y
                ph, eq = fac.backward_errors_by_column(y, rhs, r); audit.setdefault(nm, []).append([float(max(ph)), float(max(eq)), int(((np.asarray(ph) > 1e-12) | (np.asarray(eq) > 1e-12)).sum())])
        return orig(fac, rhs, *a, **k)
    fh = state['fh']; assert fh.read(32) == hashlib.sha256(rhs.tobytes()).digest(); y = np.load(fh, allow_pickle=False); h = np.load(fh, allow_pickle=False)
    r = rhs - fac.a @ y
    if mode == 'total':
        ph, eq = fac.backward_errors_by_column(y, rhs, r); audit.setdefault(name, []).append([float(max(ph)), float(max(eq)), int(((np.asarray(ph) > 1e-12) | (np.asarray(eq) > 1e-12)).sum())]); src = r
    elif mode == 'retained': src = h
    else:
        lay = layouts[-1]; keys = ['0,minus', '0,plus', '1,minus', '1,plus']; st, m = lay[keys[int(mode)]]; src = np.zeros_like(r); src[st:st + m] = (r - h)[st:st + m]
    return orig(fac, src, *a, **k)
def run(mode, name=None):
    state.update(mode=(mode, name), i=0)
    if name: state['fh'] = open(traces[name], 'rb')
    with b.execution_scope(cfg, limit_blas=True), b.compact_samples():
        res = b.solve_monostatic_rcs_2d(s, [f], list(range(361)), geometry_units=u, material_base_dir=d, strict_quality_gate=False, compute_condition_number=(mode == 'dense'))
    if name: assert not state['fh'].read(1); state['fh'].close()
    assert [(v['theta_inc_deg'], v['polarization']) for v in res['samples']] == [(i, p) for i in range(361) for p in ('VV', 'HH')]
    return np.array([complex(v['rcs_amp_real'], v['rcs_amp_imag']) for v in res['samples']]).reshape(-1, 2), res['metadata']
b.sweep.solve = solve
os.makedirs(out, exist_ok=True)
if os.environ.get('AUDIT_ONLY'): state['all'] = {n: open(t, 'rb') for n, t in traces.items()}
dense, meta = run('dense'); np.save(os.path.join(out, 'dense.npy'), dense)
rec = dict(case=case, cond=meta['condition_est_max'], gate=meta['quality_gate']['passed'], dofs=meta['dense_largest_system'], layouts=layouts[:2], digest=hashlib.sha256(dense.tobytes()).hexdigest())
for name in ([] if os.environ.get('AUDIT_ONLY') else traces):
    parts = [run(m, name)[0] for m in ('total', 'retained', '0', '1', '2', '3')]; np.save(os.path.join(out, name + '-sources.npy'), np.stack(parts, axis=2)); print(name, 'done', flush=True)
rec['audit'] = audit; json.dump(rec, open(os.path.join(out, 'dense.json'), 'w'))
