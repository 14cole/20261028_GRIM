"""Write review geometries (meters). Closed contours are clockwise like the shipped examples."""
import sys, math
from pathlib import Path
import numpy as np
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
def pairs(pts, close=True):
    pts = list(pts)
    if close: pts = pts + [pts[0]]
    return ''.join('{:.12g} {:.12g} {:.12g} {:.12g}\n'.format(*a, *b) for a, b in zip(pts, pts[1:]))
def circle(r, n, cx=0., cy=0.):
    return [(cx + r*math.cos(math.pi - 2*math.pi*i/n), cy + r*math.sin(math.pi - 2*math.pi*i/n)) for i in range(n)]
def write(name, segs, ibcs='', diel=''):
    text = 'Title: {}\n'.format(name)
    for label, props, pts, close in segs:
        text += 'Segment: {}\nproperties: {}\n{}'.format(label, props, pairs(pts, close))
    text += 'IBCS_Resistances:\n{}\nDielectrics:\n{}'.format(ibcs, diel)
    (out/(name + '.geo')).write_text(text)
N = 1440
write('circ_pec', [('body', '2 -20 0 0 0', circle(1., N), True)])
write('circ_ibc', [('body', '2 -20 10 0 0', circle(1., N), True)], ibcs='10 constant 150 80 0 0\n')
write('circ_diel', [('body', '3 -20 0 1 0', circle(1., N), True)], diel='1 4.0 -0.5 1.0 0.0\n')
write('circ_mag', [('body', '3 -20 0 1 0', circle(1., N), True)], diel='1 3.0 -0.3 2.0 -0.5\n')
write('circ_coat', [('outer', '3 -20 0 1 0', circle(1., N), True), ('core', '4 -20 0 1 0', circle(.9, N), True)],
      diel='1 6.0 -1.0 2.0 -1.0\n')
# ---- asymmetric / adversarial shapes
def kite(n, s=1.):
    t = math.pi - 2*math.pi*np.arange(n)/n
    return list(zip(s*(np.cos(t) + .65*np.cos(2*t) - .65), s*1.5*np.sin(t)))
def egg(n, a=1., b=.45, skew=.35, cx=0., cy=0., rot=0.):
    t = math.pi - 2*math.pi*np.arange(n)/n
    x = a*np.cos(t); y = b*np.sin(t)*(1 + skew*np.cos(t)) + .08*np.cos(2*t)
    c, s = math.cos(rot), math.sin(rot)
    return list(zip(cx + c*x - s*y, cy + s*x + c*y))
write('kite_pec', [('body', '2 -20 0 0 0', kite(900), True)])
write('kite_ibc', [('body', '2 -20 10 0 0', kite(900), True)], ibcs='10 constant 40 260 0 0\n')
write('kite_diel', [('body', '3 -20 0 1 0', kite(700), True)], diel='1 5.0 -0.2 1.5 -0.1\n')
write('egg_coat', [('outer', '3 -20 0 1 0', egg(800), True), ('core', '4 -20 0 1 0', egg(800, .93, .40, .35), True)],
      diel='1 9.0 -1.5 2.5 -1.2\n')
# thin sharp wedge (acute corners) with a notch, PEC
write('wedge_pec', [('body', '2 -20 0 0 0', [(-1.5, 0.), (-.2, .06), (0., .30), (.05, .06), (1.5, .02), (1.5, -.02), (.3, -.05), (-1.5, 0.)][:-1], True)])
# two nearly touching PEC bodies, different sizes (close boundaries)
write('twobody_pec', [('a', '2 -20 0 0 0', egg(500, .8, .3, .3, -0.5, 0., .2), True),
                      ('b', '2 -20 0 0 0', circle(.35, 400, .665, .12), True)])
# highly elongated strip-like PEC body 4 m x 0.004 m with non-uniform input segments
xs = np.r_[np.linspace(-2, -1.9, 40), np.linspace(-1.85, 1.2, 14), np.linspace(1.21, 2, 300)]
top = [(x, .002 + .0005*math.sin(3*x)) for x in xs]; bot = [(x, -.002) for x in xs[::-1]]
write('sliver_pec', [('body', '2 -20 0 0 0', top + bot, True)])
# open impedance sheet next to an asymmetric PEC body (mixed sheet + conductor)
sheet = [(x, 1.0 + .15*x + .1*x*x) for x in np.linspace(-.9, 1.1, 260)]
write('sheet_pec', [('body', '2 -20 0 0 0', kite(700, .6), True), ('card', '1 -20 10 0 0', sheet, False)],
      ibcs='10 constant 120 -35 0 0\n')
write('sheet_only', [('card', '1 -20 10 0 0', sheet, False)], ibcs='10 constant 120 -35 0 0\n')
# mirror-symmetric large PEC ellipse (for the reflection split) and a slightly broken copy
def ell(n, a, b, bump=0.):
    t = math.pi - 2*math.pi*np.arange(n)/n
    y = b*np.sin(t); y[n//8] += bump
    return list(zip(a*np.cos(t), y))
write('ell_sym', [('body', '2 -20 0 0 0', ell(3200, 2., .6), True)])
write('ell_broken', [('body', '2 -20 0 0 0', ell(3200, 2., .6, 1e-9), True)])
write('ell_sym_diel', [('body', '3 -20 0 1 0', ell(1700, 2., .6), True)], diel='1 3.0 -0.2 1.0 0.0\n')
print(sorted(p.name for p in out.glob('*.geo')))
