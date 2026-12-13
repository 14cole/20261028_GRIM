"""Certification safeguards at sheet-dielectric contacts. usage: t_guard.py ROOT REF.pkl"""
import sys, pickle, warnings, numpy as np
sys.path.insert(0, sys.argv[1]); ref = pickle.load(open(sys.argv[2], 'rb'))
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver
from scene import ghost_text
ANG = [7., 46., 84., 171., 217.]
B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j); Z = 120-35j
def mat(b, eps, mu): return b[:4] + (eps, mu)
def hi(eps, mu=1+0j, gap=0.): return dict(bodies=[mat(B0, eps, mu), mat(B1, 2+0j, 1+0j)], sheets=[(-.045+gap, .055, Z)])
cases = {'A': dict(bodies=[B0, B1], sheets=[(-.045, .055, Z)]), 'T55': hi(5.5+0j), 'T59': hi(5.9+0j),
         'E': dict(bodies=[mat(B0, 12+0j, 1+0j), mat(B1, 9+0j, 2+0j)], sheets=[(-.045, .055, 377+0j)]),
         'Y': hi(40+0j), 'Y100': hi(100+0j), 'Zl': dict(bodies=[mat(B0, 4-20j, 1+0j), B1], sheets=[(-.045, .055, Z)]),
         'KY5': hi(40+0j, gap=1e-5), 'KY4': hi(40+0j, gap=1e-4), 'KY6': hi(40+0j, gap=1e-6), 'KE5': hi(12+0j, gap=1e-5), 'M40': hi(2+0j, 40+0j)}
only = sys.argv[3:]
def amps(samples): return np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in samples])
def rel(a, name, te):
    r = ref.get((name, te, 'inf')); return float('nan') if r is None else np.max(abs(a-r))/np.max(abs(r))
for name, c in cases.items():
    if only and name not in only: continue
    snap = build_geometry_snapshot(*parse_geometry(ghost_text(n=16, ys=0., **c)))
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        with execution_scope(dict(factorization='dense', basis_order=1, mesh_strategy='global', assembly_threads=1, blas_threads=1), limit_blas=True):
            r = solver.solve_monostatic_rcs_2d(snap, [1.], ANG, geometry_units='meters', compute_condition_number=True)
    m = r['metadata']; j = m.get('sheet_dielectric_junctions', [])
    print('%-5s specified n=16: junction_limited=%s  contacts=%s  warned=%s  panels=%s cond=%.1e resid=%.1e | VV err %.2e  HH err %.2e' % (
        name, m.get('junction_limited'), [(round(c['normal_nu'], 4), round(c['wedge_nu'], 4), c['junction_limited'], '%.1e' % min(c['panel_lengths_m'])) for c in j],
        any('junction-limited' in x for x in m.get('warnings', [])), m.get('panel_count'), m.get('condition_est_max') or 0, m.get('residual_norm_max') or 0,
        rel(amps(r['co_solved_samples']['VV']), name, True), rel(amps(r['co_solved_samples']['HH']), name, False)), flush=True)
    for strategy in ('adaptive',):
        for what in ('pair', 'TE', 'TM'):
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    with execution_scope(dict(factorization='dense', mesh_strategy=strategy, assembly_threads=1, blas_threads=1), limit_blas=True):
                        if what == 'pair': r = solver.solve_monostatic_rcs_2d_certified(snap, [1.], ANG, geometry_units='meters')
                        else: r = solver.solve_monostatic_rcs_2d_certified_single_polarization(snap, [1.], ANG, what, geometry_units='meters')
                m = r['metadata']; mc = m['mesh_convergence']; out = []
                chans = mc.get('channels') or {('VV' if what == 'TE' else 'HH'): mc}
                for pol, te in (('VV', True), ('HH', False)):
                    if what == 'pair': a = amps(r['co_solved_samples'][pol])
                    elif (what == 'TE') == te: a = amps(r['samples'])
                    else: continue
                    est = (chans.get(pol) or {}).get('estimated_published_complex_max_normalized')
                    e = rel(a, name, te); out.append('%s true %.2e est %s ratio %s' % (pol, e, '%.2e' % est if est else None, '%.1f' % (e/est) if est else '-'))
                print('      certified %-8s %-4s: certified=%s limited=%s | %s' % (strategy, what, m.get('mesh_convergence_certified'), m.get('junction_limited'), ' ; '.join(out)), flush=True)
            except Exception as exc:
                print('      certified %-8s %-4s: %s: %s' % (strategy, what, type(exc).__name__, str(exc)[:90]), flush=True)
