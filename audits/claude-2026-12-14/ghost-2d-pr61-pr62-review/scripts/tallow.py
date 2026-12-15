"""Trace every far-list projection comparison of a hierarchical solve and measure its real roundoff.
usage: tallow.py GHOST_ROOT GEO FREQ OUT [ppw=..] [degree=..] [fault=REL]   (in-memory instrumentation only)
For each comparison: discrepancy, truncation limit, present allowance, and three operand-magnitude quantities
  B1 = || |basis| (|coeff| |x|) ||   (evaluation of the reference),  B2 = ||basis||_F ||coeff||_F  (QR/QR/SVD recompression),
  B3 = || (|x||U|) |V| ||            (evaluation of the stored factors);
real roundoff is measured with 80-bit products and an untruncated recompression.
fault=REL additionally perturbs one coefficient of the stored left factor by REL*|entry| (never stored) and records
whether the present and the operand-magnitude allowance would reject it."""
import json, os, sys, threading, warnings
import numpy as np
root, geo, freq, out = sys.argv[1:5]; kw = dict(a.split('=', 1) for a in sys.argv[5:])
os.environ['GHOST_HMATRIX_PROJECTION_CHECK'] = '1'; os.environ['GHOST_2D_MIRROR_LU'] = '0'
sys.path.insert(0, root)
import ghost_backend.compressed.hmatrix as hm
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
L = np.clongdouble; eps = np.finfo(float).eps; tl = threading.local(); lock = threading.Lock(); rows = []; pre = {}
nrm = lambda a: float(np.linalg.norm(np.asarray(a, dtype=L)))
_rec, _cross, _ver = hm.recompress, hm.cross_approximation, hm._verify_list_action
def recompress(u, v, tolerance):
    if getattr(tl, 'on', False): tl.calls.append((u, v))
    return _rec(u, v, tolerance)
def cross(*a, **k):
    proj = k.get('projection')
    if proj is None: return _cross(*a, **k)
    tl.on = True; tl.calls = []
    try: res = _cross(*a, **k)
    finally: tl.on = False
    x, expected = proj
    try: _stats(x, expected)
    except Exception:
        import traceback; traceback.print_exc(); os._exit(3)
    tl.calls = []
    return res
def _stats(x, expected):
    for (b, c), e in zip(tl.calls[-len(expected):], expected[-len(tl.calls):] if len(tl.calls) < len(expected) else expected):
        if not b.shape[1]: continue
        el = b.astype(L) @ (c.astype(L) @ x.astype(L))
        u0, v0 = _rec(b, c, -1.)
        rl = u0.astype(L) @ (v0.astype(L) @ x.astype(L))
        s = dict(rank_in=int(b.shape[1]), ref_eval=nrm(e - el), recompress=nrm(rl - el), B1=float(np.linalg.norm(abs(b) @ (abs(c) @ abs(x)))),
                 B2=float(np.linalg.norm(b)*np.linalg.norm(c)), product=nrm(el), sv_ratio=float(np.linalg.norm(b, 2)*np.linalg.norm(c, 2)))
        with lock: pre[id(e)] = (e, s)
fault = float(kw['fault']) if 'fault' in kw else None; rng = np.random.default_rng(5)
def verify(row, vector, expected, scales, limit):
    try: _trace(row, vector, expected, scales, limit)
    except Exception:
        import traceback; traceback.print_exc(); os._exit(4)
    return _ver(row, vector, expected, scales, limit)
def _trace(row, vector, expected, scales, limit):
    rs, cs = scales; left = vector * rs[row.start:row.stop]
    action = ((left @ row.u) @ row.v) * cs[row.columns]
    al = ((left.astype(L) @ row.u.astype(L)) @ row.v.astype(L)) * cs[row.columns]
    allowance = 32*eps*max(len(left), row.rank, 1)*float(np.linalg.norm(expected))
    r = dict(m=int(len(left)), w=int(row.v.shape[1]), rank=int(row.rank), limit=float(limit), present=allowance, expected=float(np.linalg.norm(expected)),
             discrepancy=float(np.linalg.norm(action - expected)), act_eval=nrm(action - al),
             B3=float(np.linalg.norm(((abs(left) @ abs(row.u)) @ abs(row.v)) * abs(cs[row.columns]))))
    p = pre.get(id(expected))
    if p is not None and p[0] is expected: r.update(p[1]); r['path'] = 'cross'
    else: r['path'] = 'exact'
    if fault is not None:
        with lock: i = int(rng.integers(row.u.shape[0])); j = int(rng.integers(row.u.shape[1]))
        u2 = row.u.copy(); u2[i, j] *= (1. + fault)
        r['fault_discrepancy'] = float(np.linalg.norm(((left @ u2) @ row.v) * cs[row.columns] - expected))
    with lock: rows.append(r)
hm.recompress, hm.cross_approximation, hm._verify_list_action = recompress, cross, verify
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw: snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
options = dict(basis_order=int(kw.get('degree', 1)), mesh_strategy='global', factorization='compressed', assembly_threads=1, blas_threads=1, angle_batch_size=48, rhs_compression='auto', dense_residual_storage='memory')
rep = dict(geo=os.path.basename(geo), freq=freq, kw=kw, error=None)
try:
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        with execution_scope(options, limit_blas=True), compact_samples():
            r = solve_monostatic_rcs_2d(snapshot, [float(freq)], np.arange(0., 360., 30.).tolist(), material_base_dir=directory, geometry_units='meters', compute_condition_number=False, strict_quality_gate=False)
    rep['ops'] = [{k: str((x.get('compressed') or {}).get(k))[:120] for k in ('operator','projection_check','hmatrix_fallback','tiles')} for x in (r['metadata'].get('compressed_factors') or [])]
    rep['dofs'] = r['metadata'].get('dense_largest_system'); rep['backend'] = r['metadata'].get('linear_backend')
except Exception as exc: rep['error'] = f'{type(exc).__name__}: {exc}'[:300]
rep['comparisons'] = len(rows); rep['rows'] = rows
def q(v): v = np.asarray(v, float); return [float(x) for x in np.quantile(v, [.5, .9, .99, 1.])] if len(v) else None
cr = [r for r in rows if r['path'] == 'cross']
if rows:
    tot = lambda r: r['act_eval'] + r.get('ref_eval', 0.) + r.get('recompress', 0.)
    rep['summary'] = dict(
        cross=len(cr), exact=len(rows) - len(cr),
        discrepancy_over_limit=q([r['discrepancy']/r['limit'] for r in rows]),
        present_allowance_over_limit=q([r['present']/r['limit'] for r in rows]),
        roundoff_over_present=q([tot(r)/r['present'] for r in rows]),
        roundoff_over_limit=q([tot(r)/r['limit'] for r in rows]),
        roundoff_over_eps_expected=q([tot(r)/(eps*r['expected']) for r in rows]),
        recompress_over_epsB2=q([r['recompress']/(eps*r['B2']) for r in cr]),
        ref_eval_over_epsB1=q([r['ref_eval']/(eps*r['B1']) for r in cr]),
        act_eval_over_epsB3=q([r['act_eval']/(eps*r['B3']) for r in rows]),
        B1_over_expected=q([r['B1']/r['expected'] for r in cr]), B2_over_expected=q([r['B2']/r['expected'] for r in cr]), B3_over_expected=q([r['B3']/r['expected'] for r in rows]),
        magnitude_bound_over_present=q([4*eps*(r.get('B1', 0.) + r.get('B2', 0.) + r['B3'])/r['present'] for r in rows]),
        roundoff_over_magnitude_bound=q([tot(r)/(4*eps*(r.get('B1', 0.) + r.get('B2', 0.) + r['B3'])) for r in rows]))
    if fault is not None:
        mb = lambda r: r['limit'] + 4*eps*(r.get('B1', 0.) + r.get('B2', 0.) + r['B3'])
        rep['summary']['fault'] = dict(relative=fault, rejected_present=int(sum(r['fault_discrepancy'] > r['limit'] + r['present'] for r in rows)),
                                       rejected_magnitude=int(sum(r['fault_discrepancy'] > mb(r) for r in rows)), rejected_limit_only=int(sum(r['fault_discrepancy'] > r['limit'] for r in rows)), of=len(rows))
json.dump(rep, open(out, 'w')); print(json.dumps({k: v for k, v in rep.items() if k != 'rows'}, indent=1))
