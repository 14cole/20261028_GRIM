"""joined_time.py CHECKOUT LOOKS FREQUENCIES: time and memory of the steps and weights for a large joined file with 1% of its samples missing at random."""
import resource, sys, time
sys.dont_write_bytecode = True; tree, looks, freqs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); sys.path[:0] = [tree]
import numpy as np
from GRIM_Backend.isar.support import look_steps, spacing_weights
rng = np.random.default_rng(1); f = (2+.004*np.arange(freqs))*1e9; a = 360*np.arange(looks)/looks
have = np.ones((looks, freqs), bool); have[looks//2:, 1::2] = False; have &= rng.random(have.shape) > .01; before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
for name, call in (('steps', lambda: look_steps(a, f, have)), ('weights', lambda: spacing_weights(a, f, have))):
    begun = time.process_time(); call(); print(f'{tree.rsplit("/", 1)[-1]} {looks} x {freqs}, {name}: {time.process_time()-begun:.1f} s, memory up to {(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss-before)/1024:.0f} MB more')
