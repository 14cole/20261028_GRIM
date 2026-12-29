"""Round dielectric bodies of weak material (foam) against my own volume solver (dipoles on a grid, nothing from GHOST).
ghost_weak_bodies.py x sphere | BODY... [eps=1.05,1.2] [cells=24] [step=10]   bodies: cone, doublecone, cylinder, ogive"""
from ghost_borkit import *
import sys, scipy.fft as fft
from scipy.sparse.linalg import LinearOperator, gmres
args = sys.argv[2:]; opt = dict(a.split('=') for a in args if '=' in a); names = [a for a in args if '=' not in a]
GHZ = 1.; LAM = C0 / 1e9 / GHZ; K = 2 * math.pi / LAM; STEP = float(opt.get('step', 10)); ANGLES = np.arange(0., 180.01, STEP)
SHAPES = {'cone': [(0, .6), (.35, -.6), (0, -.6)], 'doublecone': [(0, .7), (.35, 0), (0, -.7)], 'cylinder': [(0, .5), (.35, .5), (.35, -.5), (0, -.5)], 'ogive': [(.35 * (1 - (z / .65) ** 2), z) for z in np.linspace(.65, -.65, 13)]}


def fill(profile, d):
    """Share of each cell that is inside the body, by sampling; the grid is centered on the axis."""
    p = np.asarray(profile, float); order = np.argsort(p[:, 1], kind='stable'); top, bottom, R = p[:, 1].max(), p[:, 1].min(), p[:, 0].max()
    n = int(np.ceil(2 * R / d / 2)) * 2; m = int(np.ceil((top - bottom) / d - 1e-9)); zc = (np.arange(m) + .5) * d + (top + bottom) / 2 - m * d / 2; xc = (np.arange(n) + .5) * d - n * d / 2; sub = (np.arange(8) + .5) / 8 - .5
    x = (xc[:, None] + sub * d).ravel(); z = (zc[:, None] + sub * d).ravel(); radius = np.zeros(z.size)
    for (r1, z1), (r2, z2) in zip(p, p[1:]):
        if z1 == z2: continue
        t = (z - z1) / (z2 - z1); ok = (t >= 0) & (t <= 1); radius[ok] = np.maximum(radius[ok], (r1 + t * (r2 - r1))[ok])
    rho = np.hypot(x[:, None], x[None]); share = np.zeros((n, n, m))
    for i in range(m):
        inside = np.mean([rho <= radius[i * 8 + j] for j in range(8)], axis=0); share[:, :, i] = inside.reshape(n, 8, n, 8).mean(axis=(1, 3))
    return share, xc, zc


def volume(profile, eps, d):
    """Backscatter amplitudes (in the plane, across it), exp(-i w t), for the unit field at every angle."""
    share, xc, zc = fill(profile, d); n, _, m = share.shape; used = share > 0; e = 1 + (eps - 1) * share
    a0 = 3 * d ** 3 / (4 * math.pi) * (e - 1) / (e + 2); kd = K * d
    alpha = a0 / (1 + a0 / d ** 3 * ((-1.891531 + .1648469 * e) * kd ** 2 - 2j / 3 * kd ** 3))
    shape = (2 * n, 2 * n, 2 * m); ax = [np.where(np.arange(s) < s // 2, np.arange(s), np.arange(s) - s) * d for s in shape]; X = np.meshgrid(*ax, indexing='ij'); r = np.sqrt(sum(x * x for x in X)); r[0, 0, 0] = 1.
    g = np.exp(1j * K * r) / r; one, two = K * K * g, (1j * K * r - 1) / r ** 2 * g; hat = {}
    for i in range(3):
        for j in range(i, 3):
            u = X[i] * X[j] / r ** 2; t = one * (u - (i == j)) + two * (3 * u - (i == j)); t[0, 0, 0] = 0.; hat[i, j] = fft.fftn(t, workers=2)
    def push(P):
        F = [fft.fftn(p, shape, workers=2) for p in P]
        return np.stack([fft.ifftn(sum(hat[min(i, j), max(i, j)] * F[j] for j in range(3)), workers=2)[:n, :n, :m] for i in range(3)])
    size = 3 * n * n * m; A = LinearOperator((size, size), lambda v: (v.reshape(3, n, n, m) + alpha * push(v.reshape(3, n, n, m))).ravel(), dtype=complex); out = []
    x, y, z = np.meshgrid(xc, xc, zc, indexing='ij')
    for angle in np.radians(ANGLES):
        to = np.array([math.sin(angle), 0, math.cos(angle)]); wave = np.exp(-1j * K * (to[0] * x + to[2] * z)); row = []
        for pol in (np.array([math.cos(angle), 0, -math.sin(angle)]), np.array([0, 1., 0])):
            b = alpha * wave * pol[:, None, None, None]; P, bad = gmres(A, b.ravel(), x0=b.ravel(), rtol=1e-6, restart=40, maxiter=5); assert bad == 0
            row.append(K * K * np.sum(np.tensordot(pol, P.reshape(3, n, n, m), 1) * wave))
        out.append(row)
    return np.array(out)


cells = [int(c) for c in opt.get('cells', '20,30').split(',')]
def finest(fields): return fields[-1] + (fields[-1] - fields[0]) / ((cells[-1] / cells[0]) ** 2 - 1)     # the error falls with the square of the cell
if 'sphere' in names:
    prof = [(.4 * LAM * math.sin(t), .4 * LAM * math.cos(t)) for t in np.linspace(0, math.pi, 181)]; ANGLES = np.array([0., 50.])
    for eps in (1.05, 1.2, 2.):
        exact = abs(sphere([.4 * LAM], [], (eps, 1.), GHZ)); got = [volume(prof, eps, LAM / c) for c in cells]; print('sphere', eps, 'exact', f'{exact:.6e}', *[f'{c} cells: {np.abs(g[:, 0]) / exact}' for c, g in zip(cells, got)], 'both together', np.abs(finest(got)[:, 0]) / exact, flush=True)
for name in names:
    if name == 'sphere': continue
    pts = np.asarray(SHAPES[name], float) * LAM
    for eps in map(float, opt.get('eps', '1.05,1.2').split(',')):
        t = time.time(); fields = [volume(pts, eps, LAM / c) for c in cells]; ref = finest(fields); peak = np.abs(ref).max(0); own = np.abs(fields[-1] - ref).max() / peak.max() * 100; print(f'{name} eps {eps}: my solver, {cells[-1]} cells per wavelength against the value for {cells[0]} and {cells[-1]} together: {own:.2f}% of the peak, {time.time() - t:.0f} s', flush=True)
        snap = snapshot([('3 0 0 1 0', pts, False)], '', f'1 {eps} 0 1 0')
        for certified in (True, False):
            try: out = bor(snap, GHZ, ANGLES, certified=certified)
            except Exception as exc: print('  checked default' if certified else '  unchecked', 'refused:', str(exc)[:170], flush=True); continue
            got = np.stack([out['VV'], out['HH']], 1); got = min((got, got.conj(), got[:, ::-1], got[:, ::-1].conj()), key=lambda g: np.abs(g - ref).max()); db = 20 * np.log10(np.abs(got) / np.abs(ref)); strong = np.abs(ref) > peak.max() * 10 ** -1.5
            worst = np.abs(got - ref).max(1).argmax()
            print('  checked default' if certified else '  unchecked', f'largest error {np.abs(got - ref).max() / peak.max() * 100:.2f}% of the peak, at {ANGLES[worst]:.0f} deg; within 30 dB of the peak {np.abs(db[strong]).max():.2f} dB off at most; {out["seconds"]:.0f} s', flush=True)
