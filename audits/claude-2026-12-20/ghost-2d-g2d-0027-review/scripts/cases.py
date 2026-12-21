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

def _coat(b, case):
    """Reviewer copy of the study's coated PEC fixture (scenes.py 'coat'), with variants: coat (as published), coatlo / coathi (coating loss 0.3 / 4.0),
    coatrot (inner PEC loop rotated and moved), metal / pair / magnet (published assembly fixtures)."""
    fam, f, n = case.split('_'); f, n = int(f)/1000., int(n); t = -2*np.pi*np.arange(n)/n
    def curve(r, skew, offset=(0., 0.), theta=0.):
        a = t + theta; s = 1 + skew*(np.cos(3*a + .6) + .41*np.sin(5*a - .2))
        return offset + np.column_stack([r*np.cos(t)*s, r*np.sin(t)*s]) @ np.array([[1., .13], [.07, .824]])
    loops = [(3, '1 0', curve(.145, .126))]; mat = ['1 3.4 -0.08 1 0']
    if fam == 'metal': loops = [(2, '0 0', curve(.181, .169))]; mat = []
    elif fam == 'magnet': mat = ['1 5.2 -0.09 1.7 -0.04']
    elif fam == 'pair': loops = [(3, '1 0', curve(.091, .1, (-.114, .016))), (3, '2 0', curve(.084, .09, (.109, -.032), 1.9))]; mat += ['2 9 -0.14 1 0']
    elif fam.startswith('grain'):   # study fixture 'grain' (core permittivity 100); grainNN sets another core permittivity
        loops.append((5, '1 2', curve(.052, .08, (.028, -.017), 1.4))); mat += ['2 %s 0 1 0' % (fam[5:] or '100')]
    else:
        inner = curve(.052, .08, (-.02, .03), 0.4) if fam == 'coatrot' else curve(.052, .08, (.028, -.017), 1.4)
        loops.append((4, '1 0', inner)); mat = ['1 8.5 %s 1 0' % {'coatlo': '-0.3', 'coathi': '-4.0'}.get(fam, '-1.8')]
    text = ['Title: ' + fam]
    for j, (typ, m, xy) in enumerate(loops):
        text += ['Segment: interface' + str(j), 'properties: %d 1 0 %s' % (typ, m)]
        for p, q in zip(xy, np.roll(xy, -1, axis=0)): text.append(' '.join('%.16g' % v for v in (*p, *q)))
    text += ['', 'IBCS_Resistances:', '', 'Dielectrics:', *mat, '']
    return b.build_geometry_snapshot(*b.parse_geometry('\n'.join(text))), str(b.ROOT), f, 'meters'
_prev = shape
def shape(b, case):
    return _coat(b, case) if case.split('_')[0] in ('coat', 'coatlo', 'coathi', 'coatrot', 'metal', 'pair', 'magnet') or case.startswith('grain') else _prev(b, case)

def _wedge(b, case):
    """Reviewer's sharp-corner shapes for the adjacent-panel rule: wedge (dielectric triangle, 12 degree apex), wedgem (same, metal), dart (non-convex dielectric quadrilateral with 9 and 20 degree tips)."""
    fam, f, n = case.split('_'); f, n = int(f)/1000., int(n)
    if fam == 'dart': V = np.array([[.16, 0.], [-.09, .05], [-.02, .004], [-.11, -.06]])
    else: h = .15*np.tan(np.radians(1.5 if fam == 'sliver' else 6.)); V = np.array([[.1, 0.], [-.05, h], [-.05, -h]])   # sliver: 3 degree apex
    area = .5*np.sum(V[:, 0]*np.roll(V[:, 1], -1) - np.roll(V[:, 0], -1)*V[:, 1])
    if area > 0: V = V[::-1]
    per = [max(2, int(round(n*np.linalg.norm(q - p)/sum(np.linalg.norm(np.roll(V, -1, 0) - V, axis=1))))) for p, q in zip(V, np.roll(V, -1, 0))]
    P = np.concatenate([p + (q - p)*(np.arange(m)/m)[:, None]**(3 if fam == 'graded' else 1) for  (p, q), m in zip(zip(V, np.roll(V, -1, 0)), per)])
    typ, m = (2, '0 0') if fam == 'wedgem' else (3, '1 0'); text = ['Title: ' + fam, 'Segment: a', 'properties: %d 1 0 %s' % (typ, m)]
    for p, q in zip(P, np.roll(P, -1, axis=0)): text.append(' '.join('%.16g' % v for v in (*p, *q)))
    text += ['', 'IBCS_Resistances:', '', 'Dielectrics:', '1 4.2 -0.3 1.4 -0.1', '']
    return b.build_geometry_snapshot(*b.parse_geometry('\n'.join(text))), str(b.ROOT), f, 'meters'
_prev2 = shape
def shape(b, case):
    return _wedge(b, case) if case.split('_')[0] in ('wedge', 'wedgem', 'dart', 'sliver', 'graded') else _prev2(b, case)

def _fill(b, case):
    """Reviewer's G2D-0022 families.  fill: study grain outline with the core material line taken from env FILL (default '400 0 1 0') and shell from env OUTERMAT.
    nest: three nested penetrable regions (shell 3.4, middle env MID default '60 0 1 0', innermost 400)."""
    import os
    fam, f, n = case.split('_'); f, n = int(f)/1000., int(n); t = -2*np.pi*np.arange(n)/n
    def curve(r, skew, offset=(0., 0.), theta=0., m=n):
        tt = -2*np.pi*np.arange(m)/m; a = tt + theta; s = 1 + skew*(np.cos(3*a + .6) + .41*np.sin(5*a - .2))
        return offset + np.column_stack([r*np.cos(tt)*s, r*np.sin(tt)*s]) @ np.array([[1., .13], [.07, .824]])
    loops = [(3, '1 0', curve(.145, .126))]; mat = ['1 ' + os.environ.get('OUTERMAT', '3.4 -0.08 1 0').replace('_', ' ')]
    if fam == 'fill':
        loops.append((5, '1 2', curve(.052, .08, (.028, -.017), 1.4))); mat.append('2 ' + os.environ.get('FILL', '400 0 1 0').replace('_', ' '))
    else:
        loops.append((5, '1 2', curve(.075, .08, (.02, -.01), 1.4))); loops.append((5, '2 3', curve(.03, .05, (.03, -.02), .3, max(24, n//2))))
        mat += ['2 ' + os.environ.get('MID', '60 0 1 0').replace('_', ' '), '3 400 0 1 0']
    text = ['Title: ' + fam]
    for j, (typ, m, xy) in enumerate(loops):
        text += ['Segment: interface' + str(j), 'properties: %d 1 0 %s' % (typ, m)]
        for p, q in zip(xy, np.roll(xy, -1, axis=0)): text.append(' '.join('%.16g' % v for v in (*p, *q)))
    text += ['', 'IBCS_Resistances:', '', 'Dielectrics:', *mat, '']
    return b.build_geometry_snapshot(*b.parse_geometry('\n'.join(text))), str(b.ROOT), f, 'meters'
_prev3 = shape
def shape(b, case):
    return _fill(b, case) if case.split('_')[0] in ('fill', 'nest') else _prev3(b, case)
