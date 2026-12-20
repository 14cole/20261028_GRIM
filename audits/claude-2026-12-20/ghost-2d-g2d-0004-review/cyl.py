"""Independent check of the series error quoted in G2D-0004 (fine concentric dielectric cylinder), on unmodified main.
usage: cyl.py TREE OUTDIR [sides=2560] [threads=4]
Builds the polygonal two-region cylinder (radii 0.10 and 0.045 m, shell 3.4-0.08i, core 400, 1 GHz, 361 azimuths), solves it with the product's
fixed dense LU and direct right-hand sides, and compares with (a) my own cylindrical-harmonic series written here and (b) the product's series."""
import os, sys, json, time, hashlib
tree, out = sys.argv[1:3]; op = dict(a.split('=') for a in sys.argv[3:]); N = int(op.get('sides', 2560)); T = int(op.get('threads', 4))
for k in list(os.environ):
    if k.startswith('GHOST_'): os.environ.pop(k)
os.environ['GHOST_2D_MIRROR_LU'] = '0'
import numpy as np
from scipy import special as sp
sys.path.insert(0, os.path.join(tree, 'tools', 'GHOST'))
from ghost_backend.execution import options
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver
from ghost_backend.validation.cylinder import two_layer_dielectric_cylinder_amplitude

A0, A1, E1, E2, F = 0.10, 0.045, 3.4 - 0.08j, 400.0 + 0j, 1e9
def ring(r):
    p = [(r*np.cos(-2*np.pi*k/N), r*np.sin(-2*np.pi*k/N)) for k in range(N)] + [(r, -0.0)]
    return '\n'.join('%r %r %r %r' % (float(p[k][0]), float(p[k][1]), float(p[k+1][0]), float(p[k+1][1])) for k in range(N))
geo = os.path.join(out, 'cyl%d.geo' % N)
open(geo, 'w').write('Title: concentric dielectrics\nSegment: outer 3\nproperties: 3 1 0 1 0\n%s\nSegment: inner 5\nproperties: 5 1 0 1 2\n%s\n\nDielectrics:\n1 3.4 -0.08 1 0\n2 400 0 1 0\n' % (ring(A0), ring(A1)))

def series(pol):
    """Backscatter sum over harmonics, exp(+j w t), outgoing H2. pol 'E': electric field along the axis; 'H': magnetic field along the axis.
    Unknowns per harmonic: core a J(k2 r); shell b J(k1 r) + c H2(k1 r); outside J(k0 r) + d H2(k0 r). Returns sum of (-1)^n d_n."""
    k0 = 2*np.pi*F/299792458.0; k1 = k0*np.sqrt(E1); k2 = k0*np.sqrt(E2)
    w = (lambda k, e: k) if pol == 'E' else (lambda k, e: k/e)      # tangential H (or E) carries (k/mu) or (k/eps) times the radial derivative; mu = 1
    total = 0; n = 0; terms = []
    while True:
        J, Jp, H, Hp = (lambda z: sp.jv(n, z)), (lambda z: sp.jvp(n, z)), (lambda z: sp.hankel2(n, z)), (lambda z: sp.h2vp(n, z))
        M = np.array([[J(k2*A1), -J(k1*A1), -H(k1*A1), 0],
                      [w(k2, E2)*Jp(k2*A1), -w(k1, E1)*Jp(k1*A1), -w(k1, E1)*Hp(k1*A1), 0],
                      [0, J(k1*A0), H(k1*A0), -H(k0*A0)],
                      [0, w(k1, E1)*Jp(k1*A0), w(k1, E1)*Hp(k1*A0), -w(k0, 1)*Hp(k0*A0)]], dtype=complex)
        rhs = np.array([0, 0, J(k0*A0), w(k0, 1)*Jp(k0*A0)], dtype=complex)
        scale = np.abs(M).max(axis=0); d = (np.linalg.solve(M/scale, rhs)/scale)[3]
        t = (1 if n == 0 else 2)*(-1)**n*d; total += t; terms.append(abs(t)); n += 1
        if n > 60 and max(terms[-6:]) < 1e-17*max(terms): break
    return total, n
mine = {p: series(p) for p in 'EH'}
prod = {}
for pol in ('TE', 'TM', 'VV', 'HH'):
    try: prod[pol] = complex(two_layer_dielectric_cylinder_amplitude(A1, A0, E1, 1.0, E2, 1.0, F, pol))
    except Exception as e: prod[pol] = None
snap, base = load_geometry_snapshot(geo, {})
profile = dict(options.automatic_options(10.), mesh_strategy='global', factorization='dense', rhs_compression='off', assembly_threads=T, blas_threads=T)
t0 = time.perf_counter()
res = solver.solve_monostatic_rcs_2d(snap, [1.0], list(range(361)), geometry_units='meters', material_base_dir=base, execution_options=profile, compute_condition_number=True)
sec = time.perf_counter() - t0; m = res['metadata']
rec = dict(sides=N, unknowns=m.get('dense_largest_system'), backend=m.get('linear_backend'), cond=m.get('condition_est_max'), gate=m['quality_gate']['passed'], seconds=sec, threads=T,
           geometry_sha256=hashlib.sha256(open(geo, 'rb').read()).hexdigest(), product_series={k: (None if v is None else [v.real, v.imag]) for k, v in prod.items()},
           my_series={p: [mine[p][0].real, mine[p][0].imag, mine[p][1]] for p in mine}, channels={})
for ch in ('VV', 'HH'):
    x = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in res['samples'] if s['polarization'] == ch]); row = dict(mean_abs=float(np.abs(x).mean()), spread=float(np.abs(x - x.mean()).max()/np.abs(x).max()))
    for name, ref in prod.items():
        if ref is not None: row['vs_product_' + name] = float(np.abs(x - ref).max()/abs(ref))
    for p in 'EH':   # my sum differs from the stored amplitude by one fixed complex normalisation; fit it on the other comparison and report both the magnitude-only and the fitted complex error
        s_ = mine[p][0]; c = x.mean()/s_; row['vs_mine_%s_magnitude_ratio' % p] = float(np.abs(x).mean()/abs(s_)); row['vs_mine_%s_factor' % p] = [c.real, c.imag]
    # observed on the coarse mesh: stored amplitude = -4j times my sum; VV pairs with magnetic field along the axis, HH with electric field along the axis
    mineref = -4j*mine['H' if ch == 'VV' else 'E'][0]; pref = prod['TE' if ch == 'VV' else 'TM']
    row['error_vs_my_series'] = float(np.abs(x - mineref).max()/abs(mineref)); row['my_series_vs_product_series'] = float(abs(mineref - pref)/abs(pref)) if pref is not None else None
    rec['channels'][ch] = row
    np.save(os.path.join(out, 'cyl%d_%s.npy' % (N, ch)), x)
json.dump(rec, open(os.path.join(out, 'cyl%d.json' % N), 'w'), indent=1); print(json.dumps(rec, indent=1))
