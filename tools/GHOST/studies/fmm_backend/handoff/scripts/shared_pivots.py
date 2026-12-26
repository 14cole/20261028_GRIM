"""Threads that share one scipy.linalg.lu_factor result, with and without private pivots.

    python shared_pivots.py            # shared pivots: expect wrong answers or a crash
    python shared_pivots.py --private  # each call gets its own copy of the pivots

SciPy's getrs wrapper shifts the pivot array in place during a call. No GHOST
code path was found that solves with one factor from several threads today.
"""
from concurrent.futures import ThreadPoolExecutor
import sys

import numpy as np
import scipy
import scipy.linalg as la

n, private = 90, '--private' in sys.argv
rng = np.random.default_rng(1)
a = rng.standard_normal((n, n))+1j*rng.standard_normal((n, n))+20*np.eye(n)
b = rng.standard_normal((n, 2))+0j
x, (lu, pivots) = la.solve(a, b), la.lu_factor(a)
before = pivots.copy()


def solve(_):
    return abs(la.lu_solve((lu, pivots.copy() if private else pivots), b, check_finite=False)-x).max()


with ThreadPoolExecutor(4) as pool:
    errors = list(pool.map(solve, range(4000)))
print('scipy', scipy.__version__, 'wrong solves', sum(not e < 1e-9 for e in errors), 'of', len(errors),
      '; pivots unchanged afterwards:', bool((before == pivots).all()))
