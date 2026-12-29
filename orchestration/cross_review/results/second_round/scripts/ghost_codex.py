"""My repeat of findings of the Codex review of GHOST (comment 8177593295): ghost_codex.py x contrast|rename|bistatic."""
from ghost_borkit import *
import sys, tempfile, pathlib
which = sys.argv[2:]
if 'contrast' in which:            # a body of nearly air, one angle, the checked default: against first order scattering, which is exact there
    z = np.linspace(.065, -.065, 13); rho = .042 * (1 - (z / .065) ** 2); rho[[0, -1]] = 0.; k = 2 * math.pi * 1e9 / C0
    def born(angle, chi):
        s = np.linspace(-.065, .065, 40001); r = np.interp(s, z[::-1], rho[::-1]); a, b = 2 * k * math.cos(math.radians(angle)), 2 * k * math.sin(math.radians(angle))
        disk = math.pi * r ** 2 if b < 1e-9 else 2 * math.pi * r * sp.jv(1, b * r) / b
        return k * k * chi / (4 * math.pi) * np.trapezoid(disk * np.cos(a * s), s)
    for eps in (1.001, 1.003, 1.01, 1.03, 1.06, 1.1):
        for n in ('0', '-200'):
            snap = snapshot([(f'3 {n} 0 1 0', np.stack([rho, z], 1), False)], '', f'1 {eps} 0 1 0')
            try: out = bor(snap, 1., [60.], certified=True)
            except Exception as exc: print(f'eps {eps} N {n}: refused, {str(exc)[:110]}', flush=True); continue
            ref = born(60., eps - 1.) / (1 + (eps - 1.) / 3)
            print(f'eps {eps} N {n}: checked, dBsm VV {dbsm(out["VV"])[0]:.2f} HH {dbsm(out["HH"])[0]:.2f}, first order {20*math.log10(abs(ref)*math.sqrt(4*math.pi)):.2f}; {out["seconds"]:.0f} s', flush=True)
if 'rename' in which:
    from ghost_backend.data_tools.cem_tools import operations as op
    import inspect
    name = next(n for n in dir(op) if 'rename' in n.lower() and callable(getattr(op, n))); print(name, inspect.signature(getattr(op, name)))
    for in_place in (False, True):
        folder = pathlib.Path(tempfile.mkdtemp()); (folder / 'a.grim').write_text('first'); (folder / 'aa.grim').write_text('second')
        try: getattr(op, name)(folder, None if in_place else folder, 'a', 'aa', in_place=in_place); said = 'done'
        except Exception as exc: said = f'refused: {exc}'
        print('in place' if in_place else 'copies into the same folder', said, {f.name: f.read_text() for f in sorted(folder.iterdir())})
if 'bistatic' in which:
    from ghost_backend.twod import solver as s
    lam = C0 / 1e9; box = np.array([(-.1, -.1), (-.1, .1), (.1, .1), (.1, -.1), (-.1, -.1)]) * lam; snap = snapshot([('2 -10 0 0 0', box, False)])
    one = s.solve_monostatic_rcs_2d(snap, [1.], [0., 30.], geometry_units='meters'); two = s.solve_bistatic_rcs_2d(snap, [1.], [0.], [0., 30.], geometry_units='meters')
    print('segments in the notes of a result, monostatic and bistatic:', [r.get('metadata', {}).get('segment_count', r.get('segment_count')) for r in (one, two)])
