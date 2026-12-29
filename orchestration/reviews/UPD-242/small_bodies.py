"""Random small 2-D bodies in GHOST's Automatic, before and after UPD-242, against a much finer mesh.
small_bodies.py CHECKOUT auto SEED SECONDS OUT.npz        what the window solves by default: Automatic, checked
small_bodies.py CHECKOUT fine SEED FIRST LAST OUT.npz     the same bodies on fixed meshes: cubic elements at twice the density, and quadratic ones at 3 times
small_bodies.py compare OLD.npz NEW.npz FINE.npz
Body number k of a seed is the same in every run. Fifteen kinds: metal (corners, round, thin plates, L and U shapes), cards alone and beside metal, impedance surfaces, dielectric and magnetic blocks, coated metal,
a block on metal, a filled gap, a core in a shell, two blocks that touch, a card between two blocks; seeds from 100 on: five kinds of absorbers on metal. 0.3 to 10 GHz, 0.05 to 3 wavelengths, panel counts automatic, per wavelength or per side."""
import os, sys, time, warnings; warnings.simplefilter('ignore'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
KINDS = ('metal', 'round', 'plate', 'bent', 'card', 'card near metal', 'impedance', 'block', 'magnetic', 'coated', 'block on metal', 'filled gap', 'core in shell', 'two blocks', 'bridge')
HARD = ('teeth', 'two layers', 'impedance beside a layer', 'coated all around', 'layer over a corner')      # absorbers, seeds from 100 on
def body(seed, number):
    rng = np.random.default_rng([seed, number]); u = rng.uniform; kind = (KINDS if seed < 100 else HARD)[number % len(KINDS if seed < 100 else HARD)]; ghz = float(rng.choice([.3, 1., 3., 10.])); lam = .299792458/ghz; size = lam*10**u(-1.3, .45 if seed < 100 else -.4)
    n = int(rng.choice([0, 0, 0, 0, -int(u(12, 40)), int(u(3, 16))])); eps = lambda: f'{u(1.1, 8):.4g} {-u(0, 1)**3*2:.4g} {1 if kind != "magnetic" else round(u(1.1, 3), 3)} {0 if kind != "magnetic" else round(-u(0, 1), 3)}'
    ohm = lambda: f'constant {10**u(0, 2.8):.4g} {u(-1, 1)*200:.4g} 0 0'
    def star(corners, size): t = -np.sort((np.arange(corners)+u(.1, .9, corners))/corners)*2*np.pi; t = -np.sort(-t); r = size/2*u(.45, 1, corners); return np.stack([r*np.cos(t), r*np.sin(t)], 1)
    box = lambda x0, y0, x1, y1: np.array([[x0, y0], [x0, y1], [x1, y1], [x1, y0]]); mats = z = ''; a = size/2; b = a*u(.1, 1)
    if kind == 'metal': parts = [(f'2 {n} 0 0 0', star(int(rng.integers(3, 8)), size), 1)]
    elif kind == 'round': m = int(rng.integers(16, 90)); t = -2*np.pi*(np.arange(m)+.5)/m; parts = [(f'2 {min(n, 0)} 0 0 0', np.stack([a*np.cos(t), b*np.sin(t)], 1), 1)]
    elif kind == 'plate': h = lam*10**u(-3, -1.3)/2; s = u(0, 4)*h; parts = [(f'2 {n} 0 0 0', np.array([[-a, -h], [-a, h], [a-s, h], [a, 0], [a-s, -h]]) if s > h else box(-a, -h, a, h), 1)]
    elif kind == 'bent': w = b*u(.1, .9); parts = [(f'2 {n} 0 0 0', np.array([[-a, -b], [-a, b], [-a+w, b], [-a+w, -b+w], [a-w, -b+w], [a-w, b], [a, b], [a, -b]]) if rng.random() < .5 and 2*w < 2*a*.9 and w < 1.8*b else np.array([[-a, -b], [-a, b], [-a+w, b], [-a+w, -b+w], [a, -b+w], [a, -b]]), 1)]
    elif kind == 'card': m = int(rng.integers(1, 4)); p = np.cumsum(np.vstack([[0, 0], [size/m*np.array([np.cos(t), np.sin(t)]) for t in np.cumsum(u(-.9, .9, m))]]), 0); z = '1 '+ohm(); parts = [(f'1 {n} 1 0 0', p, 0)]
    elif kind == 'card near metal': p = star(4, size); q = p[1]/np.hypot(*p[1]); g = lam*10**u(-2.5, -.7); z = '1 '+ohm(); parts = [(f'2 {n} 0 0 0', p, 1), (f'1 {n} 1 0 0', np.array([p[1]+g*q, p[1]+(g+lam*u(.1, 1))*q]), 0)]
    elif kind == 'impedance': z = '1 '+ohm(); parts = [(f'2 {n} 1 0 0', star(int(rng.integers(3, 7)), size), 1)]
    elif kind in ('block', 'magnetic'): mats = '1 '+eps(); parts = [(f'3 {n} 0 1 0', star(int(rng.integers(3, 7)), size), 1)]
    elif kind == 'coated': p = star(int(rng.integers(3, 7)), size); mats = '1 '+eps(); parts = [(f'3 {n} 0 1 0', p*u(1.05, 1.5), 1), (f'4 {n} 0 1 0', p, 1)]
    elif kind == 'block on metal': x0, x1 = np.sort(u(-.9, .9, 2))*a; x1 = max(x1, x0+.1*a); t = lam*10**u(-2.3, -.8); mats = '1 '+eps(); parts = [(f'2 {n} 0 0 0', np.array([[x1, b], [a, b], [a, -b], [-a, -b], [-a, b], [x0, b]]), 0), (f'4 {n} 0 1 0', np.array([[x0, b], [x1, b]]), 0), (f'3 {n} 0 1 0', np.array([[x0, b], [x0, b+t], [x1, b+t], [x1, b]]), 0)]
    elif kind == 'filled gap': w = a*10**u(-1.7, -.3); x0 = u(-.5, .4)*a; x1 = x0+w; d = b*u(.1, 1.8); mats = '1 '+eps(); parts = [(f'2 {n} 0 0 0', np.array([[x1, b], [a, b], [a, -b], [-a, -b], [-a, b], [x0, b]]), 0), (f'3 {n} 0 1 0', np.array([[x0, b], [x1, b]]), 0), (f'4 {n} 0 1 0', np.array([[x0, b], [x0, b-d], [x1, b-d], [x1, b]]), 0)]
    elif kind == 'core in shell': p = star(int(rng.integers(3, 7)), size); mats = '1 '+eps()+'\n2 '+eps(); parts = [(f'3 {n} 0 1 0', p*u(1.2, 2), 1), (f'5 {n} 0 1 2', p, 1)]
    elif kind == 'two blocks': x = u(-.6, .6)*a; mats = '1 '+eps()+'\n2 '+eps(); parts = [(f'3 {n} 0 1 0', np.array([[x, -b], [-a, -b], [-a, b], [x, b]]), 0), (f'3 {n} 0 2 0', np.array([[x, b], [a, b], [a, -b], [x, -b]]), 0), (f'5 {n} 0 1 2', np.array([[x, -b], [x, b]]), 0)]
    elif seed >= 100:
        absorb = lambda: f'{u(2, 15):.4g} {-u(0, 6):.4g} {u(1, 3):.4g} {-u(0, 2):.4g}'; mats = '1 '+absorb(); t = lam*10**u(-2.7, -1.); h = .3*a; bare = lambda *top: np.vstack([top[0], [[a, -h], [-a, -h]], top[1]])
        if kind == 'teeth': m = int(rng.integers(2, 6)); w = 2*a/m; parts = [(f'3 {n} 0 1 0', np.vstack([[[-a, 0], [-a, t]]]+[[[-a+(i+.5)*w, t+b], [-a+(i+1)*w, t]] for i in range(m)]+[[[a, 0]]]), 0), (f'4 {n} 0 1 0', np.array([[-a, 0], [a, 0]]), 0), (f'2 {n} 0 0 0', bare([[a, 0]], [[-a, 0]]), 0)]
        elif kind == 'two layers': s = t*u(.3, 2); mats += '\n2 '+absorb(); parts = [(f'3 {n} 0 1 0', np.array([[-a, s], [-a, s+t], [a, s+t], [a, s]]), 0), (f'3 {n} 0 2 0', np.array([[-a, 0], [-a, s]]), 0), (f'3 {n} 0 2 0', np.array([[a, s], [a, 0]]), 0), (f'5 {n} 0 1 2', np.array([[-a, s], [a, s]]), 0), (f'4 {n} 0 2 0', np.array([[-a, 0], [a, 0]]), 0), (f'2 {n} 0 0 0', bare([[a, 0]], [[-a, 0]]), 0)]
        elif kind == 'impedance beside a layer': x0, x1 = -a*u(.1, .9), a*u(.1, .9); z = '1 '+ohm(); parts = [(f'2 {n} 1 0 0', np.array([[-a, 0], [x0, 0]]), 0), (f'4 {n} 0 1 0', np.array([[x0, 0], [x1, 0]]), 0), (f'2 {n} 1 0 0', np.array([[x1, 0], [a, 0]]), 0), (f'2 {n} 0 0 0', bare([[a, 0]], [[-a, 0]]), 0), (f'3 {n} 0 1 0', np.array([[x0, 0], [x0, t], [x1, t], [x1, 0]]), 0)]
        elif kind == 'coated all around': parts = [(f'3 {n} 0 1 0', box(-a-t, -b-t, a+t, b+t), 1), (f'4 {n} 0 1 0', box(-a, -b, a, b), 1)]
        else: parts = [(f'3 {n} 0 1 0', np.array([[-.2*a, b], [-.2*a, b+t], [a+t, b+t], [a+t, -.3*b], [a, -.3*b]]), 0), (f'4 {n} 0 1 0', np.array([[-.2*a, b], [a, b], [a, -.3*b]]), 0), (f'2 {n} 0 0 0', np.array([[a, -.3*b], [a, -b], [-a, -b], [-a, b], [-.2*a, b]]), 0)]
    else: g = lam*u(.1, 1); mats = '1 '+eps()+'\n2 '+eps(); z = '1 '+ohm(); y = u(-.6, .6)*b; parts = [(f'3 {n} 0 1 0', np.array([[-g/2, y], [-g/2, -b], [-g/2-a, -b], [-g/2-a, b], [-g/2, b]]), 1), (f'3 {n} 0 2 0', np.array([[g/2, y], [g/2, b], [g/2+a, b], [g/2+a, -b], [g/2, -b]]), 1), (f'1 {n} 1 0 0', np.array([[-g/2, y], [g/2, y]]), 0)]
    text = f'Title: {kind}\n'
    for i, (properties, points, closed) in enumerate(parts):
        ends = np.roll(points, -1, 0) if closed else points[1:]; text += f'Segment: part{i} {properties.split()[0]}\nproperties: {properties}\n'+''.join('{:.15g} {:.15g} {:.15g} {:.15g}\n'.format(*p, *q) for p, q in zip(points, ends))
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    return kind, ghz, n, size/lam, build_geometry_snapshot(*parse_geometry(text+f'IBCS_Resistances:\n{z}\nDielectrics:\n{mats}\n')), np.sort(rng.uniform(0, 360, 13)), text+f'IBCS_Resistances:\n{z}\nDielectrics:\n{mats}\n'
def field(rows): return np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in rows['co_solved_samples'][p]] for p in ('VV', 'HH')])
if __name__ == '__main__' and sys.argv[1] != 'compare':
    tree, what, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]); sys.path[:0] = [tree+'/tools/GHOST']
    from ghost_backend.execution.options import automatic_options
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
    from ghost_backend.runs.quality import scale_snapshot_panel_density
    out, begun = {}, time.time(); first, last = (0, 100000) if what == 'auto' else (int(sys.argv[4]), int(sys.argv[5]))
    for k in range(first, last):
        if what == 'auto' and time.time()-begun > float(sys.argv[4]): break
        kind, ghz, n, size, snap, looks, text = body(seed, k); looks = [float(v) for v in looks]; t = time.time()
        try:
            if what == 'auto':
                r = solve_monostatic_rcs_2d_certified(snap, [ghz], looks, geometry_units='meters', execution_options=dict(automatic_options(), assembly_threads=1, blas_threads=1)); m = r['metadata']; a = m.get('adaptive_mesh', {})
                out[f'{k}'] = field(r); out[f'{k}|how'] = f"{m.get('polynomial_degree', 1)} {'fallback' if a.get('fallback') else ''} {m.get('panel_count')} panels"
            else:
                for name, order, factor in (('', 3, 2.), ('|2', 2, 3.)): out[f'{k}{name}'] = field(solve_monostatic_rcs_2d(scale_snapshot_panel_density(snap, factor), [ghz], looks, geometry_units='meters', execution_options=dict(basis_order=order, mesh_strategy='global', factorization='dense', assembly_threads=1, blas_threads=1)))
        except Exception as exc: out[f'{k}|refused'] = f'{type(exc).__name__}: {exc}'[:600]
        out[f'{k}|s'] = time.time()-t; out[f'{k}|what'] = f'{kind}, {ghz:g} GHz, {size:.2f} wavelengths, N {n}'
        np.savez(sys.argv[-1], **out)
    print(sys.argv[-1].rsplit('/', 1)[-1], sum(k.endswith('|s') for k in out), 'bodies,', sum(k.endswith('|refused') for k in out), 'refused,', round(time.time()-begun), 's', flush=True)
elif __name__ == '__main__':
    old, new, fine = (np.load(p) for p in sys.argv[2:5]); both = sorted(int(k[:-2]) for k in old.files if k.endswith('|s') and k in new.files and k in fine.files); rows = []; db = lambda v: 20*np.log10(np.maximum(np.abs(v), 1e-300))
    for k in both:
        what = str(new[f'{k}|what']); r = [str(d[f'{k}|refused'])[:170] if f'{k}|refused' in d.files else '' for d in (old, new, fine)]
        if r[0] or r[1]: print(f'{k:4d} {what}: '+('refused before and now' if r[0] and r[1] else 'NOW REFUSED: '+r[1] if r[1] else 'no longer refused (before: '+r[0]+')'), flush=True)
        if r[2]: print(f'{k:4d} {what}: no fine result: {r[2]}')
        if r[1] or r[2]: continue
        ref = fine[f'{k}']; top = np.abs(ref).max(1, keepdims=True); sure = (np.abs(fine[f'{k}|2']-ref)/top).max(); strong = np.abs(ref) > top*10**-1.5
        e = [(np.abs(d[f'{k}']-ref)/top).max() if not q else np.nan for d, q in ((old, r[0]), (new, 0))]; b = [np.abs(db(d[f'{k}'])-db(ref))[strong].max() if not q else np.nan for d, q in ((old, r[0]), (new, 0))]; rows.append((k, *e, *b, sure, float(old[f'{k}|s']), float(new[f'{k}|s']), 'fallback' in str(new[f'{k}|how']), str(new[f'{k}|how'])[0] == '3'))
        if e[1] > .003 or (e[1] > 2*e[0] and e[1] > 5e-4) or b[1] > .25: print(f'{k:4d} {what}: error {100*e[0]:.3f} -> {100*e[1]:.3f}% of the peak, {b[0]:.2f} -> {b[1]:.2f} dB within 30 dB of it (fine meshes differ by {100*sure:.3f}%) {str(old[f"{k}|how"]) if f"{k}|how" in old.files else ""} -> {new[f"{k}|how"]}')
    v = np.array(rows, float); ok = v[:, 5] < 2e-3; v = v[ok]; have = ~np.isnan(v[:, 1])
    print(f'=== {len(both)} bodies, {len(rows)} compared, {(~ok).sum()} left out (their fine meshes differ by more than 0.2%). Error against the finest mesh, % of the peak: median {100*np.median(v[have, 1]):.4f} -> {100*np.median(v[have, 2]):.4f}, 95% {100*np.quantile(v[have, 1], .95):.3f} -> {100*np.quantile(v[have, 2], .95):.3f}, largest {100*v[have, 1].max():.3f} -> {100*v[have, 2].max():.3f}')
    print(f'    within 30 dB of the peak: largest error {np.nanmax(v[have, 3]):.2f} -> {np.nanmax(v[have, 4]):.2f} dB; closer in {(v[have, 2] < v[have, 1]).mean():.0%}; more than 1.5 times and 0.05% further off in {((v[have, 2] > 1.5*v[have, 1]) & (v[have, 2]-v[have, 1] > 5e-4)).sum()}')
    print(f'    time {v[:, 6].sum():.0f} -> {v[:, 7].sum():.0f} s, longest {v[:, 6].max():.1f} -> {v[:, 7].max():.1f} s, largest ratio {(v[:, 7]/v[:, 6]).max():.1f}; cubic in {v[:, 9].mean():.0%}, back to linear in {v[:, 8].sum():.0f}')
