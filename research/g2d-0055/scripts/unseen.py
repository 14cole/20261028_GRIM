"""Shapes written for G2D-0055 after the prototype was fixed; none was used to tune it."""
import math
MATERIALS = ['IBCS_Resistances:', '10 constant 75 -20 0 0', '11 constant 18 12 0 0', '', 'Dielectrics:',
             '1 3.4 -0.08 1 0', '4 6.2 -1.4 2.1 -0.6', '5 1.9 -0.01 1 0', '']


def blob(cx, cy, a, terms, count):
    out = []
    for i in range(count):                        # clockwise
        t = -2*math.pi*i/count
        r = a*(1 + sum(c*math.cos(m*t+p) for m, c, p in terms))
        out.append((cx + r*math.cos(t), cy + r*math.sin(t)))
    return out


def spiral(turns=1.6, count=26, inner=16., pitch=26., wall=7.):
    top = [(inner + pitch*turns*i/count, 2*math.pi*turns*i/count) for i in range(count+1)]
    f = lambda r, t: (r*math.cos(t), 1.13*r*math.sin(t))
    return [f(r, t) for r, t in reversed(top)][:] + [f(r-wall, t) for r, t in top]


SHAPES = {
    # conductor that winds around itself: dense two-dimensional interaction, deep cavity
    'whorl': (2.4, [(2, 14, '0 0 0', spiral())]),
    # strongly lossy, magnetic, smooth asymmetric body
    'ember': (1.6, [(3, 20, '0 4 0', blob(4, -7, 58, [(2, .21, .4), (3, .13, 1.9), (5, .05, .7)], 40))]),
    # lossy shell, low-index core, conductor close to the inner interface
    'nestle': (1.3, [(3, 14, '0 4 0', blob(0, 0, 72, [(2, .12, .3), (3, .07, 1.)], 28)),
                     (5, 14, '0 4 5', blob(5, 3, 47, [(2, .10, 1.2), (3, .06, .2)], 28)),
                     (4, 40, '0 5 0', [(-24, -20), (-17, 26), (33, 22), (38, -11)])]),
    # many conductors with uneven gaps, one nearly touching
    'thicket': (3.1, [(2, 26, '0 0 0', [(x+dx*s, y+dy*s) for dx, dy in ((-9, -7), (-6, 9), (10, 6), (7, -10))])
                      for x, y, s in ((-70, -30, 1), (-48.2, -21, 1.1), (-60, 40, 1.4), (-10, 5, .8), (-8, 55, 1),
                                      (25, -35, 1.6), (40, 30, 1.2), (75, 0, .9), (85, 52, 1.1))]),
    # finely coated conductor with a coating of uneven thickness
    'rind': (1.9, [(3, 13, '0 1 0', blob(0, 0, 61, [(2, .25, 0), (3, .1, .8)], 30)),
                   (4, 13, '11 1 0', blob(.8, .5, 57, [(2, .25, 0), (3, .1, .8)], 30))]),
}


def text(name):
    lines = ['Title: '+name]
    for tag, n, material, points in SHAPES[name][1]:
        lines.extend([f'Segment: part{len(lines)} {tag}', f'properties: {tag} {n} {material}'])
        for p, q in zip(points, points[1:]+points[:1]):
            lines.append(' '.join(f'{c/1000:.14g}' for c in (*p, *q)))
        lines.append('')
    return '\n'.join(lines+MATERIALS)
