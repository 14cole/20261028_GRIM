"""Independent dense controls for G2D-0007 on unmodified main.
usage: ecc.py TREE OUTDIR case=ring|ecc|lo [sides=N] [threads=4] [method=dense|auto] [budget=GiB]
ring: concentric circles 0.10 / 0.045 m, core 400.   ecc: inner points mapped (x + 0.06y + 0.012, 0.14x + 0.89y + 0.006), core 400.   lo: same mapping, core 100.
Shell 3.4-0.08i, 1 GHz, P1, 361 azimuths 0..360, VV and HH. Stores the complex fields and the quality metadata."""
import os, sys, json, time, hashlib
tree, out = sys.argv[1:3]; op = dict(a.split('=') for a in sys.argv[3:]); case = op['case']
N = int(op.get('sides', 1536 if case in ('lo', 'slim') else 2560)); T = int(op.get('threads', 4)); method = op.get('method', 'dense')
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
os.environ['GHOST_2D_MIRROR_LU'] = '0'
import numpy as np
sys.path.insert(0, os.path.join(tree, 'tools', 'GHOST'))
from ghost_backend.execution import options
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver
def pts(r, mapped):
    r = float(op.get('inner', r)) if r == 0.045 else r
    a = -2*np.pi*np.arange(N)/N; x, y = r*np.cos(a), r*np.sin(a)
    if mapped and case == 'slim': c_, s_ = np.cos(0.41), np.sin(0.41); x, y = r*np.cos(a), 0.5*r*np.sin(a); x, y = x*c_ - y*s_ + 0.012, x*s_ + y*c_ + 0.006
    elif mapped: x, y = x + 0.06*y + 0.012, 0.14*x + 0.89*y + 0.006
    p = list(zip(x, y)); p.append(p[0]); return '\n'.join('%.16g %.16g %.16g %.16g' % (*p[k], *p[k+1]) for k in range(N))
core = '100' if case in ('lo', 'slim') else '400'; tag = '%s%d%s_%s_t%d' % (case, N, ('i' + op['inner']) if 'inner' in op else '', method, T)
geo = os.path.join(out, '%s%d.geo' % (case, N))
open(geo, 'w').write('Title: %s\nSegment: outer 3\nproperties: 3 1 0 1 0\n%s\nSegment: inner 5\nproperties: 5 1 0 1 2\n%s\n\nDielectrics:\n1 3.4 -0.08 1 0\n2 %s 0 1 0\n' % (case, pts(0.10, False), pts(0.045, case != 'ring'), core))
snap, base = load_geometry_snapshot(geo, {})
profile = dict(options.automatic_options(float(op.get('budget', 10.))), mesh_strategy='global', assembly_threads=T, blas_threads=T)
if method == 'dense': profile.update(factorization='dense', rhs_compression='off')
rec = dict(tag=tag, case=case, sides=N, method=method, threads=T, geometry_sha256=hashlib.sha256(open(geo, 'rb').read()).hexdigest()); t0 = time.perf_counter()
try:
    res = solver.solve_monostatic_rcs_2d(snap, [1.0], list(range(361)), geometry_units='meters', material_base_dir=base, execution_options=profile, compute_condition_number=True, strict_quality_gate=False)
    m = res['metadata']; g = m.get('quality_gate') or {}
    rec.update(outcome='result', unknowns=m.get('dense_largest_system'), backend=m.get('linear_backend'), cond=m.get('condition_est_max'), gate=g.get('passed'), gate_reason=str(g.get('reason'))[:300],
               gate_detail={k: v for k, v in g.items() if isinstance(v, (int, float, bool, str)) and k != 'reason'}, selected=(m.get('backend_selection') or {}).get('selected'),
               residual={k: m.get(k) for k in m if 'resid' in k or 'backward' in k})
    for ch in ('VV', 'HH'):
        x = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in res['samples'] if s['polarization'] == ch]); np.save(os.path.join(out, '%s_%s.npy' % (tag, ch)), x)
        rec[ch] = dict(peak=float(np.abs(x).max()), floor_db=float(20*np.log10(np.abs(x).min()/np.abs(x).max())), endpoint=float(abs(x[0] - x[-1])/np.abs(x).max()))
except BaseException as e:
    rec.update(outcome='raised', exception=[type(e).__name__, str(e)[:400]])
rec['seconds'] = time.perf_counter() - t0
json.dump(rec, open(os.path.join(out, tag + '.json'), 'w'), default=str)
print(tag, rec['outcome'], rec.get('unknowns'), rec.get('backend'), 'cond', rec.get('cond'), 'gate', rec.get('gate'), '%.0fs' % rec['seconds'], rec.get('exception', ''), flush=True)
