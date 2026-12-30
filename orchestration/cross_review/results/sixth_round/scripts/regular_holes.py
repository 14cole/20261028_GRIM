"""regular_holes.py CHECKOUT SEED COUNT: is an exact sweep in which every m-th sample is missing left as it is, and is a rounded sweep whose step is 1.01 to 1.9 units evened?
A: exact sweeps with every m-th sample missing, any start. B: even sweeps between two typed numbers, stored to the unit. C: sectors cut out of B. D: B with up to 3% of the samples missing.
"off" is the largest distance from the true positions, in steps; stored rounding alone is off by up to half a unit."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import numpy as np
from GRIM_Backend.isar.support import without_rounding
rng = np.random.default_rng(int(sys.argv[2])); count = int(sys.argv[3])
UNITS = (.01, .05, .1, .5, 1.)
def off(x, true): d = np.asarray(x)-true; return np.ptp(d)/2
print('A: exact, every m-th missing: sweeps that were moved')
for few, many in ((3, 9), (10, 14), (15, 24), (25, 60)):
    moved = 0; far = []
    for _ in range(count):
        u = float(rng.choice(UNITS)); m = int(rng.integers(few, many+1)); n = int(rng.integers(max(60, 5*m), 900)); k = np.arange(n); start = int(rng.integers(-2000, 2000)); k = k[(k+rng.integers(m)) % m != 0]; e = np.round((start+k)*u, 9)
        x, unit = without_rounding(e); moved += unit > 0; far += [off(x, e)/u] if unit else []
    print(f'   every {few} to {many}: {moved} of {count}; moved by up to {max(far, default=0):.2f} steps')
for name in ('B: rounded, between two typed numbers', 'C: a sector cut out of B', 'D: B with up to 3% missing'):
    print(name+': how many are nearer to the true positions afterward (off by less than a quarter of a unit)')
    for low, high in ((1.01, 1.03), (1.03, 1.06), (1.06, 1.124), (1.126, 1.3), (1.3, 1.9)):
        right = worse = 0; total = 0
        while total < count:
            u = float(rng.choice(UNITS)); units = int(rng.integers(60, 1000)); N = int(round(units/rng.uniform(low, high)))+1; s = units/(N-1)
            if not low <= s <= high or units % (N-1) == 0: continue
            start = int(rng.integers(-2000, 2000)); true = (start+np.arange(N)*s)*u; stored = np.round(np.round(true/u)*u, 9)
            if name[0] == 'C': a, b = sorted(rng.integers(0, N, 2)); 
            if name[0] == 'C' and b-a < 40: continue
            if name[0] == 'C': true, stored = true[a:b], stored[a:b]
            if name[0] == 'D': kept = np.sort(rng.permutation(N)[:max(20, int(N*rng.uniform(.97, 1)))]); true, stored = true[kept], stored[kept]
            if not (np.diff(stored) > 0).all() or np.count_nonzero(np.diff(stored) > 1.5*u) < 4: continue
            total += 1; x, unit = without_rounding(stored); right += off(x, true) < .25*u; worse += off(x, true) > off(stored, true)+.05*u
        print(f'   step {low} to {high} units: {right} of {total}; farther off than stored: {worse}')
