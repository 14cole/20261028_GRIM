"""The findings of the reviewer of GHOST, repeated: ghost_findings.py NUMBER..."""
import os, sys, traceback
G = os.path.join(os.environ['TREE'], 'tools', 'GHOST'); sys.path.insert(0, G); os.chdir(G)
import numpy as np
from scipy import special as sp


def f1():
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor as solve
    from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
    lam = .299792458/6; h, r, z0 = .18*lam, .39*lam, .06*lam; k = 2*np.pi/lam
    p = [(0, z0+h/2), (r, z0-h/2), (0, z0-h/2)]; angles = [0., 33., 60., 90., 125., 180.]
    def born(e):          # first order in e - 1, at 90 degrees, for VV: my own integral over the volume
        z = np.linspace(-h/2, h/2, 4001); a = r*(.5 - z/h); x = 2*k*a; f = np.where(x > 1e-9, 2*sp.j1(x)/np.where(x > 1e-9, x, 1), 1.)*np.pi*a*a
        return (e-1)*k*k/(4*np.pi)*np.sum((f[1:]+f[:-1])/2)*(z[1]-z[0])
    for n, e in ((14, 1.), (14, 1.02), (14, 1.1), (14, 1.5), (14, 2.), (14, 4.), (48, 1.), (48, 1.02), (48, 1.1), (48, 1.5), (48, 2.), (48, 4.), (96, 1.02), (96, 1.5)):
        t = f'Title: test\nSegment: edge0\nproperties: 3 -{n} 0 1 0\n' + ''.join(' '.join(map(str, (*a, *b)))+'\n' for a, b in zip(p, p[1:])) + f'IBCS_Resistances:\nDielectrics:\n1 {e} 0 1 0\n'
        q = solve(build_geometry_snapshot(*parse_geometry(t)), [6.], angles, geometry_units='meters', workers=1)
        w = [complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in q['co_solved_samples']['VV']]; s = [10*np.log10(4*np.pi*abs(x)**2 + 1e-300) for x in w]
        print(f'elements -{n}, eps {e}: VV at 90 deg {w[3]:.4e} m = {s[3]:.1f} dBsm (Born {born(e):.4e}) | all six angles {np.round(s, 1).tolist()} | condition {q["metadata"]["condition_est_max"]:.3g} | warnings {q["metadata"]["warnings"]}', flush=True)


def f2():
    from ghost_backend.validation import cylinder as c, sphere as s
    try: import mpmath as mp
    except ImportError: mp = None
    print('mpmath', mp and mp.__version__)
    def exact(x, eps, mu=1.):         # TM, my own: slope of J inside by downward recurrence, matched to J and H outside
        N = int(x + 8*x**(1/3) + 20); n = np.arange(N+1); m = np.sqrt(eps*mu); z = m*x; top = N + 60 + int(abs(z)); d = 0.
        D = np.zeros(top+1)
        for j in range(top, 0, -1): D[j-1] = (j-1)/z - 1/(D[j] + j/z) if j <= top else 0.
        D = D[:N+1]; g = m/mu*D            # J'n(z)/Jn(z) times m/mu
        J, H = sp.jv(n, x), sp.hankel2(n, x); a = (sp.jvp(n, x) - g*J)/(g*H - sp.h2vp(n, x)); return -4j*np.sum((-1.)**n*np.where(n, 2, 1)*a)
    C = 299792458.
    for x in (5., 50., 100., 250., 500.):
        for eps in (.001, .01, .1, .5, 1.5, 4.):
            f = x*C/(2*np.pi); w = exact(x, eps); one = [c.layered_cylinder_amplitude((1., eps, 1), [], f, 'TM')]
            for q in (.5, .9, .99):
                try: one.append(c.layered_cylinder_amplitude((q, eps, 1), [(1., eps, 1)], f, 'TM'))
                except Exception as e: one.append(None)
            bad = [None if v is None else round(100*abs(v-w)/abs(w), 4) for v in one]
            if max([b for b in bad if b is not None] or [0]) > .01 or None in bad: print(f'x {x:g}, eps {eps}: error in percent, whole {bad[0]}, split at 0.5, 0.9, 0.99: {bad[1:]} (None: refused)', flush=True)
    print('all other of 30 cases within 0.01 percent')


def f3():
    from tests.test_twod_fmm import geometry, execution_scope, solver
    for cap in (47, 48, 49, 52):
        try:
            with execution_scope(dict(factorization='compressed', basis_order=1, mesh_strategy='global', compressed_storage_mib=cap, assembly_threads=1, blas_threads=1), limit_blas=True):
                q = solver.solve_monostatic_rcs_2d(geometry('glass'), [1.], [0., 45.], geometry_units='meters', compute_condition_number=True)
        except Exception as e: print(cap, 'MiB:', type(e).__name__, str(e)[:120], flush=True); continue
        m = q['metadata']['channel_metadata']['VV']; f = (m.get('compressed_factors') or [{}])[0].get('compressed', {})
        print(cap, 'MiB =', cap*2**20, '|', m['linear_backend'], f.get('stored_bytes'), '+', f.get('inverse_bytes'), '=', (f.get('stored_bytes') or 0) + (f.get('inverse_bytes') or 0), flush=True)


def f4():
    from tests.test_twod_coating_potential import solve, ferrite_box
    a, m = solve(ferrite_box(), 'automatic'); b, t = solve(ferrite_box(), 'core'); print('fields equal:', np.array_equal(a, b), '| retry:', m.get('core_coating_retry'))
    for name, row in (('Automatic', m), ('core', t), *((f'Automatic {k}', v) for k, v in m['channel_metadata'].items())): print(name, 'core_coating_used', row.get('core_coating_used'), 'reversed_potential_used', row.get('reversed_potential_used'))


for n in sys.argv[1:]:
    print(f'--- finding {n}', flush=True)
    try: globals()['f'+n]()
    except Exception: traceback.print_exc()
