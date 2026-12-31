"""MESH.npy GHZ [PLACES=20] [MOST=3] [ASIDE=.3] [WEIGHTS=.01,.1]: on the MOST worst false resonances of poles.py's file for this mesh and frequency, solve without and with E = 0 demanded
at PLACES random places inside (least squares). Reference: the looks without the resonance's part, as poles.py gives them. The field inside is told at as many other places: of the strongest look, the root of the mean square over the places and the middle one of them."""
import sys; from inner import *
def remedy(B, lu, X, P, e, w):
    """x of the least squares of Z x = V and w (P x = e), by way of the factors of Z (symmetric), for each weight w. X = Z^-1 V.
    By singular vectors, so that it also holds where factors and solutions are in single precision."""
    Y = lu_solve(lu, P.T.astype(X.dtype), check_finite=False).T; A, s, Bh = np.linalg.svd(Y.astype(complex), full_matrices=False); U = lu_solve(lu, Bh.conj().T.astype(X.dtype), check_finite=False); r = A.conj().T @ (e - P @ X)
    return [X + U @ ((s / (s ** 2 + 1 / q ** 2))[:, None] * r) for q in w]
if __name__ == '__main__':
    f0 = float(sys.argv[2]); opt = dict(a.split('=') for a in sys.argv[3:]); M = int(opt.get('PLACES', 20)); t = np.load(sys.argv[1]); B = Body(t); z = np.load(sys.argv[1].replace('gm_', 'poles_').replace('.npy', f'_{f0:g}.npz')); D = float(opt.get('ASIDE', .3)) / 1e3; W = [float(x) for x in opt.get('WEIGHTS', '.01,.1').split(',')]
    d, v, h = looks_of(az, el); L = np.concatenate([d, d]) @ TURN.T; E = np.concatenate([v, h]) @ TURN.T; places = inner_places(t, 2 * M); q = 3 * M
    def at_(f):
        k = 2 * math.pi * f * 1e9 / C0; Z = B.Z(f); row = np.median(np.linalg.norm(Z[::37], axis=1)); lu = lu_factor(Z, overwrite_a=True, check_finite=False); V = B.rhs(f, L, E); X = lu_solve(lu, V, check_finite=False); b = time.time(); P = B.inside(f, places); e = np.stack([np.exp(1j * k * (L @ p))[None] * E.T for p in places]).reshape(-1, len(L)); out = []
        for x in [X] + remedy(B, lu, X, P[:q], e[:q], [row / np.median(np.linalg.norm(P, axis=1)) * g for g in W]): r = (np.abs(e[q:] - P[q:] @ x) ** 2).reshape(M, 3, -1).sum(1); out.append((-(V * x).sum(0) / (4 * np.pi), math.sqrt(r.mean(0).max()), math.sqrt(np.median(r, 0).max())))
        return out, time.time() - b
    off = lambda F, r: '%5.1f / %5.1f%% off by more than 3 / 1 dB, most %4.1f dB' % (*[100 * (np.abs(dB(F) - dB(r)) > g).mean() for g in (3, 1)], np.abs(dB(F) - dB(r)).max())
    bad = [(np.abs(dB(F) - dB(S)) > 3).mean() for F, S in zip(z['F'], z['S'])]
    for i in np.argsort(bad)[::-1][:int(opt.get('MOST', 3))]:
        f, ref = z['f'][i], z['S'][i]; (on, sec), (lo, _) = at_(f.real), at_(f.real - D); print(f'{sys.argv[1][3:-4]}: false resonance at {f.real * 1e3:.4f} MHz, half width {abs(f.imag) * 1e3:.4f} MHz; {B.N} unknowns, {M} places, remedy for {len(W)} weights {sec:.1f} s')
        print('   as it is          ', off(on[0][0], ref), '; field inside, strongest look %.3f, middle place %.3f' % on[0][1:])
        for g, a, b in zip(W, on[1:], lo[1:]): print(f'   E = 0 inside, {g:4g}:', off(a[0], ref), '; field inside %.3f, middle place %.3f; %g MHz lower, as it is %.3f, middle place %.3f, the remedy changes' % (*a[1:], D * 1e3, *lo[0][1:]), off(b[0], lo[0][0]), flush=True)
