"""coatings.py CHECKOUT CODEX_FOLDER BODY[,BODY...] SKIN[,SKIN...] [GHZ=1.5] [H=.19,.12]: Codex's solver for coated bodies (triangles, two currents, not part of GRIM) against GHOST (disk) or the exact series (ball).
Skins in ohm, as GRIM's files hold them (positive reactance = inductive): dielectric, magnetic (the example's files at this frequency), or numbers as 0.01-188.4j."""
import os, sys
T, C = sys.argv[1:3]; sys.path[:0] = [C, T, T + '/tools/GHOST', os.path.abspath(__file__).split('/reviews/')[0] + '/cross_review/results/second_round/scripts']
import csv, time, numpy as np
import check, disk as codex
from ghost_kit import snapshot
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
arg = dict(a.split('=') for a in sys.argv[5:] if '=' in a); GHZ = float(arg.get('GHZ', 1.5)); H = [float(h) for h in arg.get('H', '.19,.12').split(',')]
WAVE = 299792458 / GHZ / 1e9; ETA = check.eta; AZ = np.arange(181.)
def ohms(name):
    if name == 'metal': return 0j
    if name in ('dielectric', 'magnetic'):
        rows = np.array([[float(v) for v in r] for r in list(csv.reader(open(f'{T}/GRIM_Backend/po/example/{name}_100mil.csv')))[1:]])
        return complex(*[np.interp(GHZ * 1e9, rows[:, 0], rows[:, k]) for k in (1, 2)])
    return complex(name)
def ghost(line, z, n=40):
    kind = f'2 {-n} 0 0 0' if z == 0 else f'2 {-n} 1 0 0'
    out = solve_monostatic_rcs_bor(snapshot([(kind, np.array(line) * WAVE, False)], '' if z == 0 else f'1 constant {z.real:.12g} {z.imag:.12g} 0 0'), [GHZ], list(AZ), geometry_units='meters', workers=1)
    return np.array([[s['rcs_db'] for s in out['co_solved_samples'][p]] for p in ('VV', 'HH')]).T.ravel()
for body in sys.argv[3].split(','):
    r, *more = [float(v) for v in body.split(':')[1:]]; ball = body.startswith('ball')
    meshes = {}
    for h in H:
        t = check.sphere(r, int(np.ceil(1.17 * r / h))) if ball else None
        if not ball: codex.R = r; t = codex.disk(h, more[0], [1.] * 4)[0]
        meshes[h] = check.Mesh(t).operators().incident(AZ)
    for name in sys.argv[4].split(','):
        z = ohms(name); began = time.time()
        if ball: ref = np.full(362, 10 * np.log10(check.mie(r, np.conj(z) / ETA, 52) * WAVE ** 2)); near = np.ones(362, bool)
        else: u = more[0] / 2; ref = ghost([(0, u), (r, u), (r, -u), (0, -u)], z); near = ref > ref.max() - 20
        told = []
        for h, g in meshes.items():
            own = check.db(g.solve(None if z == 0 else np.conj(z) / ETA, 0 if z != 0 else .05) * WAVE ** 2); off = own - ref
            told.append(f'side {g.L.max():.3f} ({len(g.t)} triangles): {(abs(off) > 3).sum()} of 362, {(abs(off) > 3)[near].sum()} of {near.sum()} near the peak, most {off[abs(off).argmax()]:+.1f} dB')
        print(f'{body:14s} {name:12s} {z.real:.2f} {z.imag:+.1f}j ohm |', ' | '.join(told), f'| peak {ref.max():.1f} dBsm, {time.time()-began:.0f} s', flush=True)
