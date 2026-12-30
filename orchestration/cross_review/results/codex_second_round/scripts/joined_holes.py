"""Sweeps joined from parts with fine and coarse frequency steps, with random missing samples:
the shown range and false copies. CHECKOUT SEED SECONDS"""
import sys, time; sys.dont_write_bytecode = True
T, seed, limit = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); sys.path[:0] = [T, T+'/tools/GHOST']
import numpy as np
from GRIM_Backend.isar.support import look_steps, supported_half_extents
C = 299792458.
rng, start = np.random.default_rng(seed), time.time()
tally = {}
while time.time()-start < limit:
    fine = float(rng.choice([5e6, 10e6, 20e6])); times = int(rng.choice([2, 3, 4])); looks = int(rng.integers(12, 60)); coarse = int(rng.integers(3, looks-2))
    f = 9e9+fine*np.arange(int(rng.integers(61, 241))); lost = float(rng.choice([0., .002, .005, .01, .02, .03, .05]))
    m = np.ones((looks, len(f)), bool); part = np.zeros(len(f), bool); part[::times] = True
    m[:coarse, ~part] = False
    m &= rng.random(m.shape) >= lost
    if min(m.sum(axis=1)) < 3: continue
    _finest, coarsest = look_steps(np.arange(float(looks)), f, m)
    wrong = coarsest[1, :coarse] < .9*times*fine      # a coarse look taken for a fine one
    key = (lost, 'few' if coarse*times < looks/4 else 'many')
    n, bad = tally.get(key, (0, 0)); tally[key] = (n+1, bad+bool(wrong.any()))
for key, (n, bad) in sorted(tally.items()): print(f'missing {key[0]:.1%}, {key[1]} coarse looks: {bad} of {n} sweeps with a coarse look taken for a fine one')
