"""Run a fixed randomized battery through one build of the native far kernel and record every output exactly.
usage: t72.py GHOST_ROOT LIBRARY.so OUT.json   (compare the JSON digests of different builds with t72cmp.py)"""
import ctypes, hashlib, json, sys, time
import numpy as np
root, lib, out = sys.argv[1:4]
sys.path.insert(0, root)
import os; os.chdir(root)
from ghost_backend.twod import operators
from ghost_backend.twod.assembly.native import far
far._dll.cache_clear(); far._dll = lambda: ctypes.CDLL(lib)      # every accessor resolves through _dll
for f in (far.library, far.flux_library, far.scatter_library, far.tile_library): f.cache_clear()
from scripts.check_twod_far_quadrature import table
rng = np.random.default_rng(7201)
digests, stats, npz = {}, dict(cases=0, none=0, masked_nonzero=0), {}
def geometry(kind, q, mb, nb, t):
    """Panels as straight segments sampled at the rule nodes; `kind` sets the separation regime."""
    def panels(count, centre, spread, length):
        c = centre + spread*rng.standard_normal((count, 2)); a = rng.uniform(0, 2*np.pi, count)
        u = np.stack([np.cos(a), np.sin(a)], 1); n = np.stack([-u[:, 1], u[:, 0]], 1)
        return c[:, None, :] + (t[None, :, None]-.5)*length*u[:, None, :], n
    if kind == 'in':      o, on = panels(mb, 0., .3, .2);   s, sn = panels(nb, [3., 1.], .3, .2)
    elif kind == 'beyond': o, on = panels(mb, 0., .3, .2);  s, sn = panels(nb, [60., 5.], .3, .2)      # all above the table: asymptotic
    elif kind == 'edge':   o, on = panels(mb, 0., .05, 1.); s, sn = panels(nb, [32., 0.], .05, 1.5)    # straddles the upper bound inside single pairs
    elif kind == 'tiny':   o, on = panels(mb, 0., 1e-3, 2e-4); s, sn = panels(nb, [2e-3, 0.], 1e-3, 2e-4)
    elif kind == 'below':  o, on = panels(mb, 0., 0., 1e-13); s, sn = panels(nb, [2e-13, 0.], 0., 1e-13) # under the table: refusal
    return o, s, on, sn
for k in (2., 3.5-.5j, 40., 25.-9j, .05):
    tab = table(k)
    for q in (3, 4, 5, 6, 7, 8, 9, 10, 12, 16, 20):
        t, w = operators._get_quadrature(q)
        for degree in (1, 2, 3):
            phi = operators._polynomial_values(t, degree)
            for kind in ('in', 'beyond', 'edge', 'tiny', 'below'):
                mb, nb = int(rng.integers(1, 7)), int(rng.integers(1, 9))
                o, s, on, sn = geometry(kind, q, mb, nb, t)
                for maskkind in ('random', 'all', 'none'):
                    mask = dict(random=rng.random((mb, nb)) > .3, all=np.ones((mb, nb), bool), none=np.zeros((mb, nb), bool))[maskkind]
                    for direction in (False, True):
                        for flags in ((1, 1, 1), (1, 1, 0), (1, 0, 0), (0, 1, 1), (0, 1, 0)):
                            for flux in ((False, True) if degree == 1 else (False,)):
                                key = '%s|q%d|p%d|%s|%s|%d|%s|%d' % (k, q, degree, kind, maskkind, direction, ''.join(map(str, flags)), flux)
                                r = far.far_block(tab, k, o, s, w, phi, on, sn, mask, direction, *map(bool, flags), direct_flux=flux)
                                stats['cases'] += 1
                                if r is None: stats['none'] += 1; digests[key] = None; continue
                                h = hashlib.sha256()
                                for a in r:
                                    h.update(b'-' if a is None else a.tobytes())
                                    if a is not None and (a[:, ~mask].any() or not np.isfinite(a).all()): stats['masked_nonzero'] += 1
                                digests[key] = h.hexdigest()
                                if maskkind == 'all' and flags == (1, 1, 1) and not flux and not direction: npz[key] = np.stack([a for a in r])
# timing: one large block per degree, q=7 (the common rule), fused S+K+K'
timing = {}
for degree, q in ((1, 5), (1, 7), (2, 7), (3, 8), (2, 9), (3, 16)):
    t, w = operators._get_quadrature(q); phi = operators._polynomial_values(t, degree); tab = table(3.5-.5j)
    r2 = np.random.default_rng(5); o = r2.random((160, q, 2)); s = r2.random((160, q, 2)) + 3; m = np.ones((160, 160), bool)
    best = 1e9
    for _ in range(7):
        t0 = time.perf_counter(); far.far_block(tab, 3.5-.5j, o, s, w, phi, o[:, 0], s[:, 0], m, False, True, True, True); best = min(best, time.perf_counter()-t0)
    timing['p%d_q%d_ns_per_pair' % (degree, q)] = best/25600*1e9
np.savez_compressed(out.replace('.json', '.npz'), **{k.replace('|', '_'): v for k, v in list(npz.items())[::40]})
json.dump(dict(lib=os.path.basename(lib), stats=stats, timing=timing, digests=digests), open(out, 'w'))
print(os.path.basename(lib), stats, {k: round(v, 1) for k, v in timing.items()})
