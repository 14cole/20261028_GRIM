"""Shapes for the G2D-0064 audit, fixed before any run. name -> (GHz, solver allowance GiB). Metres. Suffix .p2/.p3 sets the degree.
skew*/lobes*: two-interface smooth bodies from my own reference module (mfs.py), which also gives an independent physical answer.
tri3 and duo are new polygon layouts. The first versions of tri3 and duo (inner permittivities 40/215 and 300) were refused by the product condition limit
(1.9e6 and 1.7e6 against 1e6) on the candidate, so their contrast was lowered once, before any audit. pecnear and solo are controls where the weak-row logic must stay inactive."""
import numpy as np, mfs
SPEC = dict(skew400=(.9, 2.), lobes250=(1.1, 2.), tri3=(1.3, 2.), duo=(1.6, 2.), weak=(2.4, 2.), lossy=(1.0, 2.),
            pecnear=(.9, 2.), solo=(1.2, 2.), skew400fine=(.9, 3.), lobes250fine=(1.1, 3.), skew400big=(.9, 5.), skew12k=(3.0, 3.4), ring400=(1.0, 2.), lossybig=(1.0, 3.4), ringbig=(1.0, 3.4))
# material id -> eps', eps'', mu', mu''
MAT = dict(skew400={5: (3.07, -.063, 1, 0), 4: (400, 0, 1, 0)}, lobes250={5: (3.07, -.063, 1, 0), 4: (250, -1.2, 1.36, -.08)},
           tri3={1: (2.6, 0, 1, 0), 2: (20, -.5, 1, 0), 3: (90, -1.3, 1.2, 0)}, duo={1: (3.4, -.08, 1, 0), 2: (120, 0, 1, 0), 3: (2.2, -.05, 1.4, -.03)},
           weak={5: (1.05, 0, 1, 0), 4: (1.1, 0, 1, 0)}, lossy={5: (3.07, -.063, 1, 0), 4: (200, -40, 1.6, 0)},
           pecnear={5: (3.07, -.063, 1, 0), 4: (400, 0, 1, 0)}, solo={4: (300, -.2, 1, 0)}, skew12k={5: (3.07, -.063, 1, 0), 4: (9, -.2, 1, 0)})
MAT['ring400'] = {5: (3.4, -.08, 1, 0), 4: (400, 0, 1, 0)}
# skew400big was refused by the condition limit on every arm (1.9e6), so two large high-contrast cases were added afterwards.
MAT['ringbig'] = MAT['ring400']; MAT['lossybig'] = MAT['lossy']
for k in ('skew400fine', 'skew400big'): MAT[k] = MAT['skew400']
MAT['lobes250fine'] = MAT['lobes250']
def family(name): return 'lobes' if name.startswith('lobes') else 'ring' if name.startswith('ring') else 'skew'
def text(name):
    L = ['Title: '+name]
    def add(tag, n, material, pts):
        pts = [tuple(map(float, p)) for p in pts]
        L.extend(['Segment: part%d' % len(L), 'properties: %d %d %s' % (tag, n, material)])
        for p, q in zip(pts, pts[1:]+pts[:1]): L.append(' '.join('%.16g' % c for c in (*p, *q)))
        L.append('')
    cw = lambda m: -2*np.pi*np.arange(m)/m; xy = lambda z: list(zip(z.real, z.imag))
    if name in ('skew400', 'lobes250', 'weak', 'lossy', 'pecnear', 'skew400fine', 'lobes250fine', 'skew400big', 'skew12k', 'ring400', 'lossybig', 'ringbig'):
        m = dict(ring400=768, lossybig=2500, ringbig=2500, skew400fine=1000, lobes250fine=1000, skew400big=2200, skew12k=3000).get(name, 500); f = family(name)
        add(3, 1, '0 5 0', xy(mfs.curve(f, 0, cw(m))[0])); add(5, 1, '0 5 4', xy(mfs.curve(f, 1, cw(m))[0]))
        if name == 'pecnear':      # a conductor nearby: not all interfaces transmit, so the weak-row logic must not engage
            add(2, 60, '0 0 0', [(.19, -.03), (.19, .04), (.23, .05), (.24, -.02)])
    elif name == 'tri3':
        # three nested, non-concentric polygon layers; innermost is magnetic
        add(3, 60, '0 1 0', [(-.12, -.07), (-.14, .03), (-.05, .10), (.09, .08), (.13, -.02), (.04, -.10)])
        add(5, 70, '0 1 2', [(-.07, -.04), (-.08, .03), (.0, .06), (.07, .02), (.03, -.05)])
        add(5, 80, '0 2 3', [(-.03, -.015), (-.025, .025), (.035, .01)])
    elif name == 'duo':
        # a coated high-contrast body and a lossy magnetic body 3 mm apart
        add(3, 60, '0 1 0', [(-.13, -.05), (-.14, .04), (-.06, .08), (-.0015, .03), (-.0015, -.04), (-.07, -.08)])
        add(5, 80, '0 1 2', [(-.10, -.02), (-.10, .03), (-.04, .04), (-.03, -.03)])
        add(3, 60, '0 3 0', [(.0015, -.035), (.0015, .025), (.07, .07), (.12, .0), (.05, -.07)])
    elif name == 'solo':
        add(3, 1, '0 4 0', xy(mfs.curve('skew', 1, cw(700))[0]*1.6))   # one interface only
    else: raise ValueError(name)
    return '\n'.join(L+['IBCS_Resistances:', '', 'Dielectrics:']+['%d %g %g %g %g' % (i, *v) for i, v in sorted(MAT[name].items())]+[''])
