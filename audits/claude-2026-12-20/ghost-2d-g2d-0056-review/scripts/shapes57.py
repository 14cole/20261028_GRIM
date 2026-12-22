"""My sheet shapes for G2D-0054, fixed before any timing. name -> (GHz list, allowance GiB, degree). Metres."""
import numpy as np
TABLE = ['IBCS_Resistances:', '10 constant 60 -15 0 0', '11 constant 25 9 0 0', '20 linear 12 2 150 20', '21 linear 300 -40 8 1', '', 'Dielectrics:',
         '1 3.4 -0.08 1 0', '4 9 -0.2 1 0', '']
SPEC = dict(taper=([3.0], 2., 1), apart=([2.2], 2., 1), sweep=([1.9, 2.3], 2., 1), sheetbody=([1.6], 2., 1), sheetpec=([2.4], 2., 1),
            taperp2=([3.0], 2., 2), bigapart=([9.0], 3.4, 1), tight=([9.0], 1.2, 1),
            huge=([15.0], 2.9, 1), huge20=([15.0], 2.0, 1), huge14=([15.0], 1.4, 1), huge10=([15.0], 1.0, 1), huge07=([15.0], 0.7, 1))
def text(name):
    L = ['Title: '+name]
    def add(tag, n, material, pts, closed=False):
        pts = [tuple(map(float, p)) for p in pts]
        L.extend(['Segment: part%d' % len(L), 'properties: %d %d %s' % (tag, n, material)])
        for p, q in zip(pts, pts[1:]+(pts[:1] if closed else [])): L.append(' '.join('%.16g' % c for c in (*p, *q)))
        L.append('')
    if name in ('taper', 'taperp2'):
        # One bent sheet, four edges of very different length with equal panel counts, steep linear taper.
        add(1, 340 if name == 'taper' else 110, '21 0 0', [(-.21, -.03), (-.02, .05), (.03, .045), (.11, -.06), (.125, -.02)])
    elif name in ('apart', 'sweep', 'bigapart', 'tight') or name.startswith('huge'):
        m = 10 if name.startswith('huge') else 6 if name in ('bigapart', 'tight') else 1
        th = np.linspace(.4, 2.1, 5)
        add(1, 90*m, '11 0 0', [(.08*np.cos(t)-.05, .08*np.sin(t)) for t in th])
        add(1, 260*m, '20 0 0', [(.10, -.09), (.19, -.02), (.31, -.05)])
        add(1, 150*m, '10 0 0', [(.62, .31), (.66, .40)])          # far from the others
        add(1, 55*m, '21 0 0', [(-.02, -.11), (.01, -.14), (.06, -.13)])
    elif name == 'sheetbody':
        add(3, 60, '0 1 0', [(-.15, -.04), (-.12, .05), (-.02, .03), (-.03, -.05)], closed=True)
        add(1, 380, '20 0 0', [(-.10, .09), (.0, .10), (.09, .07)])
    elif name == 'sheetpec':
        add(1, 300, '21 0 0', [(-.12, .0), (-.01, .05), (.07, .03)])
        add(2, 110, '0 0 0', [(.02, -.12), (.05, -.05), (.10, -.10)], closed=True)   # closed conductor beside the sheet
    else: raise ValueError(name)
    return '\n'.join(L+TABLE)
