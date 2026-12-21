"""My shapes for G2D-0051/0052, fixed before any timing. name -> (GHz, solver allowance GiB). Metres."""
import numpy as np, mfs
TABLE = ['IBCS_Resistances:', '10 constant 60 -15 0 0', '11 constant 25 9 0 0', '20 linear 12 2 150 20', '', 'Dielectrics:',
         '1 3.4 -0.08 1 0', '2 17 0 1 0', '3 2.2 -0.05 1.4 -0.03', '4 9 -0.2 1 0', '5 3.07 -0.063 1 0', '']
SPEC = dict(star=(2.6, 2.), mix=(1.4, 2.), skew2k=(3.0, 5.), backed2=(2.0, 2.), jitter2k=(3.0, 2.), saw2k=(3.0, 2.),
            coarse=(3.0, 2.), coarsediel=(1.5, 2.),
            star10k=(14.0, 2.9), mix9k=(6.0, 2.6), skew12k=(3.0, 3.4), jitter6k=(9.0, 3.4))
def text(name):
    L = ['Title: '+name]
    def add(tag, n, material, pts, closed=True):
        pts = [tuple(map(float, p)) for p in pts]
        L.extend(['Segment: part%d' % len(L), 'properties: %d %d %s' % (tag, n, material)])
        for p, q in zip(pts, pts[1:]+(pts[:1] if closed else [])): L.append(' '.join('%.16g' % c for c in (*p, *q)))
        L.append('')
    cw = lambda m: -2*np.pi*np.arange(m)/m; xy = lambda z: list(zip(z.real, z.imag))
    if name.startswith('star'):
        a = np.array([0, 38, 77, 121, 170, 214, 255, 301])*np.pi/180; r = np.array([.11, .045, .09, .03, .12, .05, .075, .04])
        add(2, dict(star=110, star10k=1260)[name], '0 0 0', xy(r*np.exp(-1j*a)))
    elif name in ('mix', 'mix9k'):
        n = (60, 55, 180) if name == 'mix' else (440, 400, 1300)
        add(3, n[0], '0 1 0', [(-.15, -.04), (-.12, .05), (-.02, .03), (-.03, -.05)])
        add(3, n[1], '0 4 0', [(.01, -.03), (.02, .06), (.10, .02)])
        add(1, n[2], '10 0 0', [(-.10, .09), (.0, .10), (.09, .07)], closed=False)
    elif name.startswith('skew'):
        m = dict(skew12k=3000, skew2k=500)[name]
        add(3, 1, '0 5 0', xy(mfs.curve('skew', 0, cw(m))[0])); add(5, 1, '0 5 4', xy(mfs.curve('skew', 1, cw(m))[0]))
    elif name == 'backed2':
        add(3, 70, '0 3 0', [(-.09, -.02), (-.03, .07), (.08, .05), (.11, -.03), (.01, -.08)])
        add(4, 80, '11 3 0', [(-.02, -.01), (.01, .03), (.05, -.02)])
    elif name.startswith('jitter'):
        # Lossy magnetic body. Every panel is one edge; neighbours differ in length by up to about 8:1.
        m = dict(jitter2k=2000, jitter6k=6000)[name]; rng = np.random.default_rng(56)
        gaps = rng.uniform(.25, 2., m); gaps[::7] *= .5; t = -2*np.pi*np.cumsum(gaps)/gaps.sum()
        add(3, 1, '0 3 0', xy((.07+.022*np.cos(2*t-.4)+.011*np.sin(3*t)+.004*np.cos(7*t))*np.exp(1j*t)+.01))
    elif name == 'saw2k':
        # Conductor with 1000 teeth: neighbouring panels meet at sharp, unequal angles and lengths.
        m = 2000; rng = np.random.default_rng(57); t = cw(m)
        r = .12*(1+np.where(np.arange(m) % 2, 1., -1.)*rng.uniform(.0012, .0030, m))
        add(2, 1, '0 0 0', xy(r*np.exp(1j*t)))
    elif name == 'coarse':
        # About 8.5 panels per wavelength: electrical length sum just under the 1.5 limit.
        add(2, 1, '0 0 0', xy(.3*np.exp(1j*cw(160))))
    elif name == 'coarsediel':
        # Outside under the limit, inside (index about 1.84) over it: both routes in one solve.
        add(3, 1, '0 1 0', xy((.3+.04*np.cos(3*cw(150)))*np.exp(1j*cw(150))))
    else: raise ValueError(name)
    return '\n'.join(L+TABLE)
