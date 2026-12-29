"""Noise-free, nonmagnetic Debye samples (relaxation, no resonance): how many get a wrong branch without a note, and the mildest one."""
import sys
import numpy as np
from freddy_slab import slab, debye
from ibc.s_parameters import extract, SParameters, SampleSetup
n = wrong = noted = 0; mild = []
for lo, hi in ((8., 12.), (8.2, 12.4), (2., 18.), (12.4, 18.)):
    q = np.linspace(lo, hi, 201)
    for einf in (2, 3, 4):
        for de in (4, 8, 12, 16):
            for fr in (3, 6, 10, 15):
                for d in (.003, .006, .01, .015, .02, .028):
                    eps = debye(q, einf, de, fr); s11, s21 = slab(q, eps, np.ones(201, complex), d)
                    if abs(s21).min() < 3e-3: continue
                    n += 1
                    try: x = extract(SParameters(q, s11, s21), SampleSetup(d, s_error=1e-4))
                    except ValueError: continue
                    if np.median(abs(x.eps*x.mu-eps)/abs(eps)) < .1: continue
                    wrong += 1
                    if x.notes and any('uncertain' in t or 'cannot have' in t or 'branch' in t for t in x.notes): noted += 1; continue
                    m = 100; mild.append((round(float(abs(s21).min()), 4), d*1e3, (lo, hi), f'{einf}+{de}/(1+jf/{fr})', f'exact eps {eps[m]:.3f}', f'got eps {x.eps[m]:.3f} mu {x.mu[m]:.3f}', x.branch, tuple(t[:80] for t in x.notes)))
mild.sort(key=lambda r: -r[0]); print(n, 'samples, wrong branch', wrong, 'of these with a note', noted, 'silent', len(mild)); [print('  ', *r) for r in mild[:4]]; print('   thinnest:', *min(mild, key=lambda r: r[1]) if mild else ())
