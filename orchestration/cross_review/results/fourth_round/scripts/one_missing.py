"""one_missing.py: a rounded even sweep of 60 deg, each inner look left out once. How often do the sectors become two? (function level, old and new)"""
import numpy as np; from both import *; from decimal import Decimal, ROUND_HALF_UP
def hu(v, d): return np.array([float(Decimal(repr(round(float(x), 9))).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP)) for x in v])
for step, dec in ((.25, 1), (.15, 1), (1.5, 0), (2.5, 0), (.75, 1), (1/3, 1), (.125, 2), (.35, 1), (.4, 1)):
    for name, r in (('half up', hu), ('half even', lambda v, d: np.round(v, d))):
        for start in (0., 7.05):
            t = start + step * np.arange(int(60 / step)); a = r(t, dec); n = len(a); k = []
            for tag, g in (('old', old_g), ('new', new_g)):
                split = [i for i in range(3, n - 3) if len(g.aperture_bands(range(n - 1), np.delete(a, i))[0]) > 1]; k.append(f'{tag} {len(split)} of {n - 6}')
            i = split[0] if split else None
            if split: print(f'{step:.4g} deg, {dec} decimals, {name}, from {start:g}: {", ".join(k)}', '' if i is None else f'e.g. without {a[i]:g}: {np.delete(a, i)[i-3:i+3].tolist()}')
