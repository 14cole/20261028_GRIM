"""Shapes for the G2D-0059 review, fixed before any run. name -> (GHz, solver allowance GiB). Metres.
New here: gap2, dense17, fins. 'pebbles' copies the coordinates of the submitter's adverse two-body case so that its result
can be re-measured with independent seeds. Everything else is reused from my G2D-0051 review (never run with streaming before)."""
import shapes56
TABLE = ['IBCS_Resistances:', '10 constant 60 -15 0 0', '11 constant 25 9 0 0', '20 linear 12 2 150 20', '', 'Dielectrics:',
         '1 3.4 -0.08 1 0', '2 17 0 1 0', '3 2.2 -0.05 1.4 -0.03', '4 9 -0.2 1 0', '5 3.07 -0.063 1 0', '6 3.7 -0.2 1 0', '7 2.24 -0.03 1.69 -0.018', '']
SPEC = dict(shapes56.SPEC); SPEC.update(gap2=(5.0, 2.), dense17=(10.0, 2.), fins=(8.0, 2.), pebbles=(6.35, 2.), gap2big=(5.0, 3.4), coarsebig=(45.0, 2.))
def text(name):
    if name in shapes56.SPEC: return shapes56.text(name)
    L = ['Title: '+name]
    def add(tag, n, material, pts):
        pts = [tuple(map(float, p)) for p in pts]
        L.extend(['Segment: part%d' % len(L), 'properties: %d %d %s' % (tag, n, material)])
        for p, q in zip(pts, pts[1:]+pts[:1]): L.append(' '.join('%.16g' % c for c in (*p, *q)))
        L.append('')
    if name in ('gap2', 'gap2big'):
        # Lossy dielectric and lossy magnetic body facing each other across a 2 mm parallel gap (wavelength 60 mm).
        n = 90 if name == 'gap2' else 460
        add(3, n, '0 1 0', [(-.10, -.05), (-.11, .04), (-.03, .07), (-.001, .02), (-.001, -.03), (-.04, -.07)])
        add(3, n, '0 3 0', [(.001, -.025), (.001, .03), (.06, .08), (.11, .01), (.05, -.06)])
    elif name == 'dense17':
        # Permittivity 17: inside the body the wavenumber is 4.1 times larger, so many near pairs exceed the series range.
        add(3, 180, '0 2 0', [(-.05, -.03), (-.06, .02), (.0, .05), (.055, .015), (.03, -.04)])
    elif name == 'fins':
        # Conductor with three 1.5 mm fins: opposite faces closer than a panel length, and 40:1 neighbouring panel sizes.
        add(2, 100, '0 0 0', [(-.12, -.03), (-.12, .0), (-.08, .0), (-.08, .06), (-.0785, .06), (-.0785, .0), (-.02, .0), (-.02, .09),
                              (-.0185, .09), (-.0185, .0), (.05, .0), (.05, .05), (.0515, .05), (.0515, .0), (.12, .0), (.12, -.03)])
    elif name == 'coarsebig':
        # Added after the first results to measure the cost of rejected batches: a conducting circle at 8.5 panels per
        # wavelength, where every regular near batch leaves the series range and returns to the stock routine.
        import numpy as np
        z = .3*np.exp(-2j*np.pi*np.arange(2400)/2400); add(2, 1, '0 0 0', list(zip(z.real, z.imag)))
    elif name == 'pebbles':
        mm = lambda pts: [(x*.001, y*.001) for x, y in pts]
        add(3, 176, '0 6 0', mm([(-216, -61), (-221, 49), (-133, 107), (-31, 62), (-28, -46), (-127, -105)]))
        add(3, 193, '0 7 0', mm([(15, 4), (69, 100), (185, 46), (164, -68), (78, -33)]))
    else: raise ValueError(name)
    return '\n'.join(L+TABLE)
