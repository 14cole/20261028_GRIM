"""My unseen shapes for G2D-0041, fixed before timing. name -> (text, GHz, solver allowance GiB)."""
import numpy as np, mfs
TABLE = ['IBCS_Resistances:', '10 constant 60 -15 0 0', '11 constant 25 9 0 0', '20 linear 12 2 150 20', '', 'Dielectrics:',
         '1 3.4 -0.08 1 0', '2 17 0 1 0', '3 2.2 -0.05 1.4 -0.03', '4 9 -0.2 1 0', '5 3.07 -0.063 1 0', '']
SPEC = dict(starlong=(80.0, 5.0), starmid=(55.0, 5.0), star6k=(8.0, 5.0), star10k=(14.0, 2.9), mix9k=(6.0, 2.6), skew12k=(3.0, 3.4), skew2k=(3.0, 5.0))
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
        add(2, dict(star6k=740, star10k=1260, starlong=740, starmid=740)[name], '0 0 0', xy(r*np.exp(-1j*a)))
    elif name == 'mix9k':
        add(3, 440, '0 1 0', [(-.15, -.04), (-.12, .05), (-.02, .03), (-.03, -.05)])
        add(3, 400, '0 4 0', [(.01, -.03), (.02, .06), (.10, .02)])
        add(1, 1300, '10 0 0', [(-.10, .09), (.0, .10), (.09, .07)], closed=False)
    elif name.startswith('skew'):
        m = dict(skew12k=3000, skew2k=500)[name]
        add(3, 1, '0 5 0', xy(mfs.curve('skew', 0, cw(m))[0])); add(5, 1, '0 5 4', xy(mfs.curve('skew', 1, cw(m))[0]))
    else: raise ValueError(name)
    return '\n'.join(L+TABLE)
