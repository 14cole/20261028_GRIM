"""One look missing in a rounded even sweep: false splits, with the azimuths as they are, and with missing_steps given the true size of the 32-bit error (in memory)."""
import inspect, collections, numpy as np
import GRIM_Backend.isar.support as S, GRIM_Backend.isar.geometry as G
def count(kind, place, N=800, seed=6):
    rng = np.random.default_rng(seed); c = collections.Counter(); ex = None
    for t in range(N):
        d = int(rng.choice([1, 2, 3])); r = float(rng.uniform(1.12, 3.9)); st = r*10.**-d; m = int(rng.integers(40, 500)); m = min(m, int(14/st))
        true = place + rng.uniform(0, .5) + st*np.arange(m); p = np.delete(np.round(true, d), int(rng.integers(3, m - 3)))
        if np.any(np.diff(p) <= 0): continue
        q = p.astype(np.float32).astype(float) if kind == 'float32' else p
        b = len(G.aperture_bands(list(range(len(q))), q)[0]); c['n'] += 1; c[d] += b > 1
        if b > 1 and ex is None: ex = (d, round(r, 3), m, p[0], b)
    return dict(c), ex
for kind in ('float64', 'float32'):
    for place in (0., 60., 170., 345.): print(kind, place, count(kind, place))
src = inspect.getsource(S.missing_steps)
S._extra = 0.
old = S._rounding_units
def patched(steps, error): return old(steps, max(error, S._extra))
S._rounding_units = patched; S._extra = 5e-7*345
print('with the error of the real azimuth: float32 345', count('float32', 345.), ' 170', count('float32', 170.))
