"""Reviewer's check of the adjacent-panel assembly patch (G2D-0018).  One real solve per case on unmodified main; every call of the
adjacent-panel integrator is also given to the patched copy of the same module and all returned arrays are compared byte for byte.
The baseline result is always the one returned, so the solve itself is the unmodified one.  Thread CPU time of each copy is taken in ABBA / BAAB order.
usage: ident.py BASE_TREE FAST_TREE CASES_DIR OUT.jsonl method case [case ...]     method: dense | auto"""
import os, sys, json, time, hashlib, importlib.util
base, fast, casedir, out, method, *cases_ = sys.argv[1:]
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = '1'
import numpy as np
sys.path.insert(0, os.path.join(base, 'tools', 'GHOST', 'scripts')); sys.path.insert(1, casedir)
import benchmark_twod_asymmetric as b
from ghost_backend.execution.options import validate_options
from ghost_backend.twod import operators as old
sp = importlib.util.spec_from_file_location('ghost_backend.twod.operators_patched', os.path.join(fast, 'tools', 'GHOST', 'ghost_backend', 'twod', 'operators.py'))
new = importlib.util.module_from_spec(sp); sp.loader.exec_module(new)
assert old.__file__.startswith(base) and new.__file__.startswith(fast) and open(old.__file__, 'rb').read() != open(new.__file__, 'rb').read()
import cases
W = '_integrate_linear_touching_pairs_sk_batched'; fo, fn = getattr(old, W), getattr(new, W)
st = {}
ar = old._acute_touching_rule
def acute(*a, **k): st['acute'] += 1; return ar(*a, **k)
old._acute_touching_rule = acute
def both(*a, **k):
    order = [0, 1, 1, 0] if st['calls'] % 2 == 0 else [1, 0, 0, 1]; t = [0, 0]; res = [None, None]
    for q in order:
        t0 = time.thread_time_ns(); y = (fo, fn)[q](*a, **k); t[q] += time.thread_time_ns() - t0; res[q] = y
    y0, y1 = res; assert len(y0) == len(y1)
    for u, v in zip(y0, y1):
        if u is None or v is None: assert u is None and v is None; continue
        same = u.shape == v.shape and u.dtype == v.dtype and u.tobytes() == v.tobytes()
        if not same: st['diff'] += 1; st['maxdiff'] = max(st['maxdiff'], float(np.max(np.abs(u - v))) if u.shape == v.shape else float('inf'))
        st['h'].update(u.tobytes())
    n = len(a[1]) if len(a) > 1 and hasattr(a[1], '__len__') else -1
    st['calls'] += 1; st['pairs'] += max(n, 0); st['small'] += n <= 2; st['t0'] += t[0]; st['t1'] += t[1]
    return y0
setattr(old, W, both)
for case in cases_:
    s, d, f, u = cases.shape(b, case)
    cfg = validate_options(dict(assembly_threads=1, blas_threads=1, basis_order=1, mesh_strategy='global', angle_batch_size=256, **(dict(factorization='dense', rhs_compression='off') if method == 'dense' else {})))
    st.update(calls=0, pairs=0, small=0, diff=0, maxdiff=0.0, acute=0, t0=0, t1=0, h=hashlib.sha256())
    with b.execution_scope(cfg, limit_blas=True), b.compact_samples():
        res = b.solve_monostatic_rcs_2d(s, [f], list(range(0, 360, 3)), geometry_units=u, material_base_dir=d, strict_quality_gate=False)
    row = dict(case=case, method=method, calls=st['calls'], pairs=st['pairs'], small_calls=int(st['small']), acute_rule_calls=st['acute'] // 4, arrays_differing=st['diff'], max_abs_diff=st['maxdiff'],
               base_cpu=st['t0']/2e9, patched_cpu=st['t1']/2e9, digest=st['h'].hexdigest()[:16])
    print(json.dumps(row), flush=True); open(out, 'a').write(json.dumps(row) + '\n')
