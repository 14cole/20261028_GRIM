"""Finding 9: for which numbers of samples does a usual percentile come out one rank too high?"""
import numpy as np
from fractions import Fraction
for p in (5, 7, 10, 15, 20, 25, 50, 55, 60, 70, 75, 80, 85, 90, 95, 99, 99.9):
    n = np.arange(1, 20001); q = float(p)/100.
    got = np.maximum(np.ceil(q*n).astype(int)-1, 0); exact = np.array([-(-Fraction(str(p))*int(k)//100) for k in n], dtype=int)-1
    bad = n[got != exact]; print(p, 'wrong for', len(bad), 'of 20000 sizes', bad[:8].tolist(), 'always one rank too high' if len(bad) and np.all((got-exact)[got != exact] == 1) else '')
