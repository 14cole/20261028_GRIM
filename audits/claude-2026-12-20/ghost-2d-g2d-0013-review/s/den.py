"""Reviewer's dense reference for a G2D-0013 case on unmodified main, with an exact condition number.
usage: den.py BASE_TREE CASES_DIR OUTDIR CASE [t=1] [exact=1] [f=GHz]
The geometry text comes from the study's cases.py (the test specification) through a stub that only captures the text; it is written to a .geo file and loaded by the product reader.
exact=1 captures the dense matrix when the product estimates its condition and computes the exact 1-norm condition of the same row/column scaled matrix by explicit inversion."""
import os, sys, json, time, hashlib, types
tree, casedir, out, case, *rest = sys.argv[1:]; op = dict(a.split('=') for a in rest); T = int(op.get('t', 1))
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
os.environ['GHOST_2D_MIRROR_LU'] = '0'
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = str(T)
import numpy as np
sys.path.insert(0, os.path.join(tree, 'tools', 'GHOST')); sys.path.insert(1, casedir)
import cases
stub = types.SimpleNamespace(parse_geometry=lambda text: (text,), build_geometry_snapshot=lambda text: text, ROOT='.')
text, _, f, units = cases.shape(stub, case); f = float(op.get('f', f)); tag = '%s_dense_t%d' % (case, T) + (('_f' + op['f']) if 'f' in op else '')
if 'dual' in op:   # exchange permittivity and permeability in every material (duality check: VV and HH must exchange)
    head, tail = text.split('Dielectrics:\n'); rows = [r.split() for r in tail.strip().splitlines()]
    text = head + 'Dielectrics:\n' + '\n'.join(' '.join([r[0], r[3], r[4], r[1], r[2]]) for r in rows) + '\n'; tag += '_dual'
geo = os.path.join(out, case + ('_dual' if 'dual' in op else '') + '.geo'); open(geo, 'w').write(text + '\n')
from ghost_backend.execution import options
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver
from ghost_backend.linalg.dense import DenseFactor
rec = dict(tag=tag, case=case, f=f, threads=T, geometry_sha256=hashlib.sha256(open(geo, 'rb').read()).hexdigest(), exact=[])
if 'exact' in op:
    orig = DenseFactor._condition
    def cond(self, *a, **k):
        r = orig(self, *a, **k)
        row, col = self._condition_scaling[:2]; e = np.asarray(self.a)/row[:, None]/col[None, :]
        n1 = float(np.abs(e).sum(axis=0).max()); inv = np.linalg.inv(e); i1 = float(np.abs(inv).sum(axis=0).max())
        chk = float(np.abs(inv @ e - np.eye(len(e))).max())
        s = np.linalg.svd(e, compute_uv=False) if len(e) <= 5000 else None
        rec['exact'].append(dict(n=len(e), estimate=self.diagnostics.get('condition_est'), method=self.diagnostics.get('condition_method'), norm1=n1, inv_norm1=i1, exact_cond1=n1*i1, identity_defect=chk,
                                 cond2=None if s is None else float(s[0]/s[-1])))
        return r
    DenseFactor._condition = cond
snap, base = load_geometry_snapshot(geo, {})
profile = dict(options.automatic_options(10.), mesh_strategy='global', assembly_threads=T, blas_threads=T, factorization='dense', rhs_compression='off')
t0 = time.perf_counter()
res = solver.solve_monostatic_rcs_2d(snap, [f], list(range(361)), geometry_units=units, material_base_dir=base, execution_options=profile, compute_condition_number=True, strict_quality_gate=False)
m = res['metadata']; g = m.get('quality_gate') or {}
rec.update(unknowns=m.get('dense_largest_system'), backend=m.get('linear_backend'), cond=m.get('condition_est_max'), gate=g.get('passed'), gate_reason=str(g.get('reason'))[:300], seconds=time.perf_counter() - t0,
           residual={k: m.get(k) for k in m if 'resid' in k or 'backward' in k})
for ch in ('VV', 'HH'):
    x = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in res['samples'] if s['polarization'] == ch]); np.save(os.path.join(out, '%s_%s.npy' % (tag, ch)), x)
    rec[ch] = dict(peak=float(np.abs(x).max()), floor_db=float(20*np.log10(np.abs(x).min()/np.abs(x).max())), endpoint=float(abs(x[0] - x[-1])/np.abs(x).max()))
json.dump(rec, open(os.path.join(out, tag + '.json'), 'w'), default=str)
print(tag, rec['unknowns'], rec['backend'], 'cond', rec['cond'], 'gate', rec['gate'], '%.0fs' % rec['seconds'], [(e['estimate'], e['exact_cond1'], e['cond2']) for e in rec['exact']], flush=True)
