"""Exact sweeps in which single looks are missing: does GRIM leave the positions alone, and is the shown area right?

usage: exact_with_missing.py CHECKOUT SEED COUNT        COUNT random sweeps for each length and number of missing looks
"""
import sys
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from GRIM_Backend.isar import support
rng = np.random.default_rng(int(sys.argv[2])); F = np.arange(9.5e9, 10.51e9, 2e7); step = .5
undo = getattr(support, 'without_rounding', None)
print('looks   missing: positions changed / area less than 0.7 of the right one / more than 1.4 times the right one')
for n in (16, 20, 24, 30, 41, 61, 91, 181):
    row = []
    for k in (1, 2, 3, 4, 6, 9, 15):
        if k > n/5: continue
        tot = moved = small = large = 0
        while tot < int(sys.argv[3]):
            gone = np.sort(rng.choice(np.arange(1, n-1), k, False))
            if k > 1 and np.diff(gone).min() < 2: continue
            e = np.delete(step*np.arange(n), gone); tot += 1
            if undo: moved += not np.array_equal(undo(e)[0], e)
            c = support.look_steps(e, F)[1][0].max()/step; small += c > 1.4; large += c < .7
        row.append(f'{k}: {100*moved/tot:.1f}/{100*small/tot:.1f}/{100*large/tot:.1f}%')
    print(f'{n:5d}  ', '  '.join(row), flush=True)
