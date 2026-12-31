"""MESH.npy GHZ [WHICH=0] [SEEDS=3] [WEIGHT=.01]: how many places inside does the remedy need? On the worst false resonance of poles.py's file (WHICH=1: the second worst).
Reference: the looks without the resonance's part, as poles.py gives them."""
import sys; from cure import *
f0 = float(sys.argv[2]); opt = dict(a.split('=') for a in sys.argv[3:]); t = np.load(sys.argv[1]); B = Body(t); z = np.load(sys.argv[1].replace('gm_', 'poles_').replace('.npy', f'_{f0:g}.npz')); i = np.argsort([-(np.abs(dB(F) - dB(S)) > 3).mean() for F, S in zip(z['F'], z['S'])])[int(opt.get('WHICH', 0))]; f, ref = z['f'][i].real, z['S'][i]; g = float(opt.get('WEIGHT', .01))
d, v, h = looks_of(az, el); L = np.concatenate([d, d]) @ TURN.T; E = np.concatenate([v, h]) @ TURN.T
def one(f):
    Z = B.Z(f); row = np.median(np.linalg.norm(Z[::37], axis=1)); lu = lu_factor(Z, overwrite_a=True, check_finite=False); V = B.rhs(f, L, E); return row, lu, V, lu_solve(lu, V, check_finite=False)
row, lu, V, X = one(f); k = 2 * math.pi * f * 1e9 / C0; off = lambda x: np.abs(dB(-(V * x).sum(0) / (4 * np.pi)) - dB(ref)); print(sys.argv[1], f'{f * 1e3:.4f} MHz, weight {g:g}, as it is: {100 * (off(X) > 3).mean():.1f}% more than 3 dB off, most {off(X).max():.1f} dB')
for n in (1, 2, 3, 5, 10, 20, 40, 60, 100):
    out = []
    for s in range(int(opt.get('SEEDS', 3))):
        places = inner_places(t, n, seed=10 + s); P = B.inside(f, places); e = np.stack([np.exp(1j * k * (L @ p))[None] * E.T for p in places]).reshape(-1, len(L)); x = remedy(B, lu, X, P, e, [g * row / np.median(np.linalg.norm(P, axis=1))])[0]; q = off(x); out.append(f'{100 * (q > 3).mean():5.1f}% / {q.max():4.1f} dB')
    print(f'  {n:3d} places: more than 3 dB off / most  ' + ' | '.join(out), flush=True)
