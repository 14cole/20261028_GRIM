"""Frequency-dependent body permittivity crossing the junction threshold. usage: t_freq.py ROOT MATDIR"""
import sys, warnings, numpy as np
sys.path.insert(0, sys.argv[1]); D = sys.argv[2]
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver
from scene import ghost_text
ANG = [7., 46., 84., 171., 217.]; F = [.8, 1.0, 1.2]; EPS = [3.0, 5.0, 40.0]
head = open(sys.argv[1] + '/ghost_backend/geometry/geometries/material_examples/radome_material.csv', encoding='utf-8-sig').read().splitlines()
hdr = [l for l in head if l.strip() and not l.startswith('#')][0]; print('table header:', hdr)
scale = 1e9 if 'hz' in hdr.lower() and 'ghz' not in hdr.lower() else 1.
open(D + '/step.csv', 'w').write(hdr + '\n' + ''.join('%.9g,%g,0,1,0\n' % (f*scale, e) for f, e in zip(F, EPS)))
B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2+0j, 1+0j); Z = 120-35j
base = ghost_text([B0, B1], [(-.045, .055, Z)], 0., n=16); tab = base.replace('1 3.4 -0.08 1 0', '1 step.csv')
opts = dict(factorization='dense', basis_order=1, mesh_strategy='global', assembly_threads=1, blas_threads=1)
def amps(r, pol): return np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['co_solved_samples'][pol]])
def go(fn, text, freqs, *a, **k):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        with execution_scope(opts, limit_blas=True):
            return fn(build_geometry_snapshot(*parse_geometry(text)), freqs, ANG, *a, geometry_units='meters', material_base_dir=D, **k)
r = go(solver.solve_monostatic_rcs_2d, tab, F, compute_condition_number=True); m = r['metadata']
print('sweep specified: junction_limited=%s warned=%s' % (m['junction_limited'], any('junction-limited' in w for w in m['warnings'])))
for c in m['sheet_dielectric_junctions']:
    print('   %.1f GHz x=%+.3f |eps|=%.3g nu=%.4f limited=%s h_min=%.1e' % (c['frequency_ghz'], c['point_m'][0], c['eps_abs'], c['normal_nu'], c['junction_limited'], min(c['panel_lengths_m'])))
vv = amps(r, 'VV').reshape(len(F), -1); hh = amps(r, 'HH').reshape(len(F), -1)
for i, (f, e) in enumerate(zip(F, EPS)):
    s = go(solver.solve_monostatic_rcs_2d, base.replace('1 3.4 -0.08 1 0', '1 %g 0 1 0' % e), [f], compute_condition_number=True)
    a, b = amps(s, 'VV'), amps(s, 'HH')
    print('%.1f GHz eps=%g: sweep-with-table vs single constant run VV %.1e HH %.1e ; single run limited=%s panels %s (sweep max panels %s)' % (
        f, e, np.max(abs(vv[i]-a))/np.max(abs(a)), np.max(abs(hh[i]-b))/np.max(abs(b)), s['metadata']['junction_limited'], s['metadata']['panel_count'], m['panel_count']))
for label, freqs in (('all three', F), ('0.8 and 1.0 only', F[:2]), ('1.2 only', F[2:])):
    for what in ('pair', 'TM'):
        try:
            r = go(solver.solve_monostatic_rcs_2d_certified, tab, freqs) if what == 'pair' else go(solver.solve_monostatic_rcs_2d_certified_single_polarization, tab, freqs, 'TM')
            print('certified %-4s %-17s: certified=%s limited=%s' % (what, label, r['metadata'].get('mesh_convergence_certified'), r['metadata'].get('junction_limited')))
        except Exception as exc: print('certified %-4s %-17s: %s' % (what, label, type(exc).__name__))
