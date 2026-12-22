"""New sheet shapes for G2D-0056, fixed before any run; the G2D-0054 review shapes are reused only as inactive-path controls
and for the matched large case. name -> (GHz list, allowance GiB, degree). Metres."""
import numpy as np
import shapes57, shapes56
TABLE = ['IBCS_Resistances:', '12 constant 140 35 0 0', '13 constant 9 -4 0 0', '22 linear 20 -6 420 60', '23 linear 250 30 30 -10', '', 'Dielectrics:', '']
SPEC = dict(hook=([2.6], 2., 1), wedge=([3.4], 2., 1), trio=([2.0], 2., 1), hookp2=([2.6], 2., 2), triodense=([2.0], 2., 1),
            triobig=([14.0], 3.4, 1))
SPEC.update({k: v for k, v in shapes57.SPEC.items() if k in ('huge', 'sheetbody', 'sheetpec')})
SPEC.update(skew2k=([3.0], 5., 1), skew12k=([3.0], 3.4, 1))
def text(name):
    if name.startswith('skew'): return shapes56.text(name)
    if name in ('huge', 'sheetbody', 'sheetpec'): return shapes57.text(name)
    L = ['Title: '+name]
    def add(n, material, pts):
        pts = [tuple(map(float, p)) for p in pts]
        L.extend(['Segment: part%d' % len(L), 'properties: 1 %d %s 0 0' % (n, material)])
        for p, q in zip(pts, pts[1:]): L.append(' '.join('%.16g' % c for c in (*p, *q)))
        L.append('')
    if name in ('hook', 'hookp2'):
        # A J-shaped sheet: long shank, then a tightening curl. Constant reactive impedance.
        t = -np.pi/2+np.linspace(0, 1, 9)**.8*3.6
        curl = [(.14+.05*np.exp(-.3*(a+np.pi/2))*np.cos(a), .03+.05*np.exp(-.3*(a+np.pi/2))*np.sin(a)) for a in t]
        add(150 if name == 'hook' else 50, '12', [(-.19, -.02)]+curl)
    elif name == 'wedge':
        # Two tapered sheets meeting at 25 degrees without touching; opposite taper directions and unequal density.
        add(420, '22', [(-.15, .004), (.02, .004), (.09, .03)])
        add(260, '23', [(-.15, -.004), (.0, -.07), (.03, -.075)])
    elif name in ('trio', 'triodense', 'triobig'):
        m = 13.5 if name == 'triobig' else 1.5
        add(int(210*m), '13', [(-.20, -.10), (-.11, -.06), (-.07, .02)])
        add(int(120*m), '22', [(.02, .11), (.05, .12), (.13, .09), (.14, .05)])
        add(int(95*m), '12', [(.45, -.30), (.47, -.21)])
    else: raise ValueError(name)
    return '\n'.join(L+TABLE)
