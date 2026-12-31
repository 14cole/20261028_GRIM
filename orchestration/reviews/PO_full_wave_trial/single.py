"""MESH.npy GHZ [WHICH=0]: the remedy with all large steps in single precision, on false resonance number WHICH (0 the worst) of poles.py's file, in four forms of the small last step."""
import sys; from cure import *
f0 = float(sys.argv[2]); opt = dict(a.split('=') for a in sys.argv[3:]); M = 20; t = np.load(sys.argv[1]); B = Body(t); z = np.load(sys.argv[1].replace('gm_', 'poles_').replace('.npy', f'_{f0:g}.npz')); i = np.argsort([-(np.abs(dB(F) - dB(S)) > 3).mean() for F, S in zip(z['F'], z['S'])])[int(opt.get('WHICH', 0))]; f, ref = z['f'][i].real, z['S'][i]
d, v, h = looks_of(az, el); L = np.concatenate([d, d]) @ TURN.T; E = np.concatenate([v, h]) @ TURN.T; k = 2 * math.pi * f * 1e9 / C0; q = inner_places(t, 2 * M); m = 3 * M; c8, c16 = np.complex64, np.complex128
Z = B.Z(f); row = np.median(np.linalg.norm(Z[::37], axis=1)); V = B.rhs(f, L, E); P = B.inside(f, q); e = np.stack([np.exp(1j * k * (L @ p))[None] * E.T for p in q]).reshape(-1, len(L)); w = row / np.median(np.linalg.norm(P, axis=1))
off = lambda x: '%5.1f / %5.1f%%, most %4.1f dB' % ((lambda a: (100 * (a > 3).mean(), 100 * (a > 1).mean(), a.max()))(np.abs(dB(-(V * x).sum(0) / (4 * np.pi)) - dB(ref))))
lu = lu_factor(Z.astype(c8), check_finite=False); X = lu_solve(lu, V.astype(c8), check_finite=False); A = P[:m]; print(sys.argv[1], f'{f * 1e3:.4f} MHz, half width {abs(z["f"][i].imag) * 1e3:.4f} MHz, matrix, factors and solutions in single precision; as it is', off(X))
Y = lu_solve(lu, A.T.astype(c8), check_finite=False).T; W = lu_solve(lu, Y.conj().T, check_finite=False)
def small(kind, g):
    if kind == 'all in single': K = Y @ Y.conj().T; return X + W @ np.linalg.solve(K + (np.eye(m) / g ** 2).astype(c8), e[:m].astype(c8) - A.astype(c8) @ X)
    x, y, u = X.astype(c16), Y.astype(c16), W.astype(c16)
    if kind == 'last step in double': return x + u @ np.linalg.solve(y @ y.conj().T + np.eye(m) / g ** 2, e[:m] - A @ x)
    a, s, b = np.linalg.svd(y, full_matrices=False)          # the solves with rows of the same size
    u = lu_solve(lu, b.conj().T.astype(c8), check_finite=False).astype(c16)
    if kind == 'by singular vectors': return x + u @ ((s / (s ** 2 + 1 / g ** 2))[:, None] * (a.conj().T @ (e[:m] - A @ x)))
    c = A @ u; return x + u @ np.linalg.lstsq(np.concatenate([g * c, np.eye(m) * np.linalg.norm(Z @ u, axis=0)]), np.concatenate([g * (e[:m] - A @ x), np.zeros((m, x.shape[1]))]), rcond=None)[0]     # least squares over the span of u, with P u as it really is
for kind in ('all in single', 'last step in double', 'by singular vectors', 'least squares over them'): print(f'  {kind:24s}' + ' | '.join(f'{g:g}: {off(small(kind, g * w))}' for g in (.001, .003, .01, .03, .1, .3)), flush=True)
