"""Reviewer wrapper: the study's cases plus two irregular multi-core cases (trio, knot)."""
import numpy as np
import kitcases
kit = kitcases.shape
def shape(b, case):
    fam, f, n = case.split('_')
    if fam not in ('trio', 'knot', 'oval'): return kit(b, case)
    f, n = int(f)/1000., int(n); L = ['Title: reviewer ' + case]
    def loop(label, count, mat, rx, ry, x, y, turn, wob):
        t = -2*np.pi*np.arange(count)/count; s = 1 + wob*np.cos(3*t + .3); c_, s_ = np.cos(turn), np.sin(turn)
        X = rx*np.cos(t)*s; Y = ry*np.sin(t)*s; P = np.stack([X*c_ - Y*s_ + x, X*s_ + Y*c_ + y], 1)
        kind = 3 if mat.endswith(' 0') else 5; L.extend(['Segment: %s %d' % (label, kind), 'properties: %d 1 0 %s' % (kind, mat)])
        for p, q in zip(P, np.roll(P, -1, 0)): L.append(' '.join('%.16g' % z for z in [*p, *q]))
    if fam == 'oval':
        loop('shell', n, '1 0', .1, .092, 0, 0, .3, .02); loop('core', n, '1 2', .05, .031, -.015, .01, .8, 0.)
        L += ['', 'Dielectrics:', '1 3.4 -0.08 1 0', '2 400 0 1 0', '']
        return b.build_geometry_snapshot(*b.parse_geometry('\n'.join(L))), str(b.ROOT), f, 'meters'
    loop('shell', n, '1 0', .1, .085, 0, 0, .12, .04)
    if fam == 'trio':
        loop('a', 5*n//8, '1 2', .030, .022, -.038, .004, .5, .05); loop('b', 24, '1 3', .0022, .0015, .041, -.012, -.3, .1); loop('c', 12, '1 4', .0012, .0009, .020, .046, .7, .08)
    else:
        loop('a', 48, '1 2', .004, .003, -.05, .01, .5, .05); loop('b', 20, '1 3', .0018, .0014, .045, -.02, -.3, .1); loop('c', 10, '1 4', .001, .0008, .0, .05, .7, .08)
    L += ['', 'Dielectrics:', '1 3.4 -0.08 1 0', '2 400 0 1 0', '3 11 -0.4 1.8 -0.04', '4 6 -0.2 1.3 -0.02', '']
    return b.build_geometry_snapshot(*b.parse_geometry('\n'.join(L))), str(b.ROOT), f, 'meters'
