"""[GHZ=1.5] [SIZE=.17] [THICK=2] [PLACES=20] [WEIGHTS=.1,.3,1] [DRAWS=3]: the remedy in a flat body, 30 x 20 x THICK inches, with sharp edges, where every place inside is close to the skin.
Places are found as a program for any body would: random ones inside, the deepest half of them. Nearest false resonance to GHZ; reference: the looks without its part."""
import sys; from cure import *
opt = dict(a.split('=') for a in sys.argv[1:]); f0 = float(opt.get('GHZ', 1.5)); lam = C0 / f0 / 1e9; size = float(opt.get('SIZE', .17)) * lam; M = int(opt.get('PLACES', 20)); thick = float(opt.get('THICK', 2)); D = np.array([30, 20, thick]) * .0254
def box(D, h):
    out = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3; u, v = (np.linspace(-.5, .5, max(1, math.ceil(D[i] / h)) + 1) * D[i] for i in (b, c)); i, j = np.meshgrid(range(len(u) - 1), range(len(v) - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); odd = (i + j) % 2 == 1
        q = np.zeros((len(i), 4, 3)); q[..., b] = np.stack([u[i], u[i + 1], u[i + 1], u[i]], 1); q[..., c] = np.stack([v[j], v[j], v[j + 1], v[j + 1]], 1); q[..., a] = D[a] / 2; two = np.where(odd[:, None, None, None], q[:, [[0, 1, 3], [1, 2, 3]]], q[:, [[0, 1, 2], [0, 2, 3]]]).reshape(-1, 3, 3); low = two.copy(); low[..., a] *= -1; out += [two, low[:, ::-1]]
    return np.concatenate(out)
def inside(t, q):
    """The solid angle under which each place sees the skin, over 4 pi: 1 inside."""
    a, b, c = (t[None, :, i] - q[:, None] for i in range(3)); la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c)); return (2 * np.arctan2(np.einsum('nmx,nmx->nm', a, np.cross(b, c)), la * lb * lc + (a * b).sum(2) * lc + (b * c).sum(2) * la + (c * a).sum(2) * lb)).sum(1) / (4 * np.pi)
def deep_places(t, count, seed=1):
    rng = np.random.default_rng(seed); lo, hi = t.min((0, 1)), t.max((0, 1)); keep = []; many = 0; near = np.concatenate([t.mean(1), t.reshape(-1, 3), (t + np.roll(t, 1, 1)).reshape(-1, 3) / 2])
    while many < 4 * count: q = rng.uniform(lo, hi, (200, 3)); q = q[inside(t, q) > .5]; keep.append(q); many += len(q)
    q = np.concatenate(keep); deep = np.array([np.linalg.norm(near - p, axis=1).min() for p in q]); order = np.argsort(-deep)[:2 * count]; pick = rng.permutation(order)[:count]; return q[pick], deep[pick]
t = box(D, size); B = Body(t); d, v, h = looks_of(az, el); L = np.concatenate([d, d]) @ TURN.T; E = np.concatenate([v, h]) @ TURN.T
def look(f): Z = B.Z(f); row = np.median(np.linalg.norm(Z[::37], axis=1)); lu = lu_factor(Z, overwrite_a=True, check_finite=False); V = B.rhs(f, L, E); return row, lu, V, lu_solve(lu, V, check_finite=False)
# the nearest zeros of Z(f): eigenvalues of Z^-1 dZ/df
def nearest(f, k=6):
    dZ = (B.Z(f + 5e-5) - B.Z(f - 5e-5)) / 1e-4; row, lu, V, X = look(f); w, x = eigs(LinearOperator((B.N, B.N), lambda y: lu_solve(lu, dZ @ y, check_finite=False), dtype=complex), k=k, which='LM', tol=1e-8); return sorted(f - 1 / w, key=lambda z: abs(z.real - f))
f = f0
for i in range(4): r = [z for z in nearest(f) if abs(z.imag) < 2e-3]; f = r[0].real
print(f'{thick:g} in thick: {B.N} unknowns, sides {size / .0254:.2f} in, {size / lam:.2f} wavelengths; false resonance at {f * 1e3:.4f} MHz, half width {abs(r[0].imag) * 1e3:.4f} MHz; the next at', ' '.join(f'{z.real * 1e3:.2f}' for z in r[1:4]), flush=True)
hw = max(abs(r[0].imag), 2.5e-6); W = [float(x) for x in opt.get('WEIGHTS', '.1,.3,1').split(',')]; lo, hi, on = look(f - 40 * hw), look(f + 40 * hw), look(f); ref = -((lo[2] * lo[3]).sum(0) + (hi[2] * hi[3]).sum(0)) / (8 * np.pi); base = -(lo[2] * lo[3]).sum(0) / (4 * np.pi); off = lambda x: np.abs(dB(-(on[2] * x).sum(0) / (4 * np.pi)) - dB(ref)); e = np.abs(dB(base) - dB(ref)); row, lu, V, X = on; k = 2 * math.pi * f * 1e9 / C0
print(f'   reference: the mean of {40 * hw * 1e3:.3f} MHz below and above; one of them against it {100 * (e > 3).mean():.1f} / {100 * (e > 1).mean():.1f}%, most {e.max():.1f} dB'); print(f'   as it is                {100 * (off(X) > 3).mean():5.1f} / {100 * (off(X) > 1).mean():5.1f}% off by more than 3 / 1 dB, most {off(X).max():4.1f} dB')
for s in range(int(opt.get('DRAWS', 3))):
    q, deep = deep_places(t, 2 * M, seed=1 + s); P = B.inside(f, q); e = np.stack([np.exp(1j * k * (L @ p))[None] * E.T for p in q]).reshape(-1, len(L)); m = 3 * M; w = row / np.median(np.linalg.norm(P, axis=1))
    for g, x in zip([0] + W, [X] + remedy(B, lu, X, P[:m], e[:m], [w * g for g in W])): r = (np.abs(e[m:] - P[m:] @ x) ** 2).reshape(M, 3, -1).sum(1); print(f'   E = 0 inside, {g:5g}, draw {s + 1}: {100 * (off(x) > 3).mean():5.1f} / {100 * (off(x) > 1).mean():5.1f}%, most {off(x).max():4.1f} dB; field inside, strongest look {r.mean(0).max() ** .5:.3f}, middle place {np.median(r, 0).max() ** .5:.3f}; places {deep.min() / .0254:.2f} to {deep.max() / .0254:.2f} in from the skin', flush=True)
