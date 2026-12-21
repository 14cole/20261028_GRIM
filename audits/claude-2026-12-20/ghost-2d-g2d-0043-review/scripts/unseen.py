"""My unseen shapes for G2D-0039, fixed before any timing. Coordinates in metres. None is taken from the cloud panel."""
import numpy as np
import mfs
FREQ = dict(circle=3.0, star=2.6, bean=3.1, arcs=2.4, ring=0.87, skew=1.1, backed2=2.0, mix=1.4, skewbig=1.1, starbig=5.2)
TABLE = ['IBCS_Resistances:', '10 constant 60 -15 0 0', '11 constant 25 9 0 0', '20 linear 12 2 150 20', '', 'Dielectrics:',
         '1 3.4 -0.08 1 0', '2 17 0 1 0', '3 2.2 -0.05 1.4 -0.03', '4 9 -0.2 1 0', '5 3.07 -0.063 1 0', '']
def text(name):
    L = ['Title: '+name]
    def add(tag, n, material, pts, closed=True):
        pts = [tuple(map(float, p)) for p in pts]
        L.extend(['Segment: part%d' % len(L), 'properties: %d %d %s' % (tag, n, material)])
        for p, q in zip(pts, pts[1:]+(pts[:1] if closed else [])): L.append(' '.join('%.16g' % c for c in (*p, *q)))
        L.append('')
    cw = lambda m: -2*np.pi*np.arange(m)/m
    xy = lambda z: list(zip(z.real, z.imag))
    if name == 'circle': add(2, 1, '0 0 0', xy(.06*np.exp(1j*cw(700))))
    elif name in ('star', 'starbig'):
        a = np.array([0, 38, 77, 121, 170, 214, 255, 301])*np.pi/180; r = np.array([.11, .045, .09, .03, .12, .05, .075, .04])
        add(2, 110 if name == 'star' else 400, '0 0 0', xy((r*np.exp(-1j*a))))
    elif name == 'bean':
        t = cw(260); add(2, 3, '10 0 0', xy((.07+.025*np.cos(2*t-.4)+.012*np.sin(3*t))*np.exp(1j*t)*(1+.0j)+.01))
    elif name == 'arcs':
        th = np.linspace(.3, 2.9, 181); add(1, 2, '11 0 0', xy(.09*np.exp(1j*th)), closed=False)
        add(1, 260, '20 0 0', [(-.11, -.035), (.02, -.06), (.13, -.02)], closed=False)
    elif name == 'ring':
        add(3, 1, '0 1 0', xy(.10*np.exp(1j*cw(328)))); add(5, 1, '0 1 2', xy(.045*np.exp(1j*cw(328))))
    elif name in ('skew', 'skewbig'):
        m = 300 if name == 'skew' else 900
        add(3, 1, '0 5 0', xy(mfs.curve('skew', 0, cw(m))[0])); add(5, 1, '0 5 4', xy(mfs.curve('skew', 1, cw(m))[0]))
    elif name == 'backed2':
        add(3, 70, '0 3 0', [(-.09, -.02), (-.03, .07), (.08, .05), (.11, -.03), (.01, -.08)])
        add(4, 80, '11 3 0', [(-.02, -.01), (.01, .03), (.05, -.02)])
    elif name == 'mix':
        add(3, 60, '0 1 0', [(-.15, -.04), (-.12, .05), (-.02, .03), (-.03, -.05)])
        add(3, 55, '0 4 0', [(.01, -.03), (.02, .06), (.10, .02)])
        add(1, 180, '10 0 0', [(-.10, .09), (.0, .10), (.09, .07)], closed=False)
    else: raise ValueError(name)
    return '\n'.join(L+TABLE)
