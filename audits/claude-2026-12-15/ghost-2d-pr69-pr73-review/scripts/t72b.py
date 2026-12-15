"""Refusal path of the native far kernel: a table whose lower bound lies above some distances must return None
(the caller's exact-kernel fallback) for every build, never a partially accumulated block. usage: t72b.py GHOST_ROOT LIB.so"""
import ctypes, sys, os
from types import SimpleNamespace
import numpy as np
root, lib = sys.argv[1:3]; sys.path.insert(0, root); os.chdir(root)
from ghost_backend.twod import operators
from ghost_backend.twod.assembly.native import far
far._dll.cache_clear(); far._dll = lambda: ctypes.CDLL(lib)
for f in (far.library, far.flux_library): f.cache_clear()
from scripts.check_twod_far_quadrature import table
rng = np.random.default_rng(72); res = {}
for k in (2., 3.5-.5j):
    full = table(k); cut = int(np.searchsorted(full.bounds, 1.0))
    short = SimpleNamespace(bounds=np.ascontiguousarray(full.bounds[cut:]), normalized_power=np.ascontiguousarray(full.normalized_power[cut:]), native_checked=True)
    for q in (5, 7, 8, 9, 16, 12):
        t, w = operators._get_quadrature(q)
        for degree in (1, 2, 3):
            phi = operators._polynomial_values(t, degree)
            obs = rng.random((4, q, 2))*.2; far_src = rng.random((6, q, 2))*.2 + 3.; near_src = far_src.copy(); near_src[2] = rng.random((q, 2))*.2 + [.6, 0.]   # one source panel closer than the table start
            mask = np.ones((4, 6), bool)
            for flags in ((True, True, True), (True, False, False)):
                ok = far.far_block(short, k, obs, far_src, w, phi, obs[:, 0], far_src[:, 0], mask, False, *flags)
                ref = far.far_block(full, k, obs, far_src, w, phi, obs[:, 0], far_src[:, 0], mask, False, *flags)
                bad = far.far_block(short, k, obs, near_src, w, phi, obs[:, 0], near_src[:, 0], mask, False, *flags)
                masked = mask.copy(); masked[:, 2] = False
                skipped = far.far_block(short, k, obs, near_src, w, phi, obs[:, 0], near_src[:, 0], masked, False, *flags)
                key = (ok is not None and all(a is None or b is None or np.array_equal(a, b) for a, b in zip(ok, ref)), bad is None, skipped is not None and not any(a[:, :, 2].any() for a in skipped if a is not None))
                res[key] = res.get(key, 0)+1
print(os.path.basename(lib), '(truncated table equals full table, close pair refused, masked close pair accepted and left zero):', res)
