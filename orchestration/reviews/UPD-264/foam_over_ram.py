"""foam_over_ram.py CHECKOUT [EPS=1.05] [check] [N=0]

A light layer over a dense one, 10 GHz: a plug of 4 mm radius in 1 mm of RAM (eps 8 - 0.5j, mu 1.5 - 0.8j; the plug has 5% more eps),
with 1.8 mm of foam over it. A foam of eps 1.05 is nearly air, so the answer is that of the plug without the foam to within
a few tenths of a dB outside deep minima: first order in the 5%, as in fastener_exact.py weak, number 0.
"""
import os, sys, time
sys.argv, given = [sys.argv[0], sys.argv[1], 'weak', 'only=0', 'accept', *[a for a in sys.argv[2:]]], sys.argv[2:]
here = os.path.dirname(os.path.abspath(__file__))
source = open(os.path.join(here, 'fastener_exact.py')).read()
__file__ = os.path.join(here, 'fastener_exact.py')
exec(compile(source[:source.index("if kind in ('weak', 'guided'):")], __file__, 'exec'), globals())

FOAM, H, T, A = complex(opt.get('EPS', '1.05')), .0018, .001, .004
eps, mu = 8 - .5j, 1.5 - .8j
bottom = -H - T
parts = [('4 0 0 2 0', [[0., bottom], [A, bottom]], False), ('5 0 0 3 2', [[0., -H], [A, -H]], False), ('5 0 0 1 2', [[A, -H], [A, bottom]], False),
         ('3 0 0 3 0', [[0., 0.], [2 * A, 0.]], False), ('5 0 0 3 1', [[A, -H], [2 * A, -H]], False), ('4 0 0 1 0', [[A, bottom], [2 * A, bottom]], False)]
f, misfit, seconds = solved(parts, [(eps, mu), (eps * 1.05, mu), (FOAM, 1 + 0j)])
z, w = np.polynomial.legendre.leggauss(12)
z, w = T * (z + 1) / 2, w * T / 2
q = 2. * 2. * np.pi / WAVE * np.sin(np.radians(LOOKS)) * A
disk = np.pi * A ** 2 * np.where(q > 1e-9, 2. * j1(np.maximum(q, 1e-9)) / np.maximum(q, 1e-9), 1.)
right = []
for field in slab(eps, mu, T):
    total = 0.
    for at, weight in zip(z, w):
        e, h = field(at)
        total = total + weight * (eps * .05 * sum(x * x for x in e))
    right.append((2. * np.pi / WAVE) ** 2 / (4. * np.pi) * disk * total)
tell(f'plug in RAM under {1e3 * H:g} mm of foam, eps {FOAM.real:g}', f, np.array(right), misfit, seconds)
