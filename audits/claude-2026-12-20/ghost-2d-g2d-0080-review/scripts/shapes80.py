"""Cases for the G2D-0080 fault study: the pinned portfolio keys, plus this audit's own withheld geometries."""
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
import numpy as np


def _poly(points):
    return list(zip(points, points[1:]+points[:1]))


def text(name):
    lines = ['Title: '+name]

    def add(code, count, materials, coords, closed=True):
        lines.extend(['Segment: part%d' % len(lines), 'properties: %d %d %s' % (code, count, materials)])
        for a, b in zip(coords, coords[1:]+(coords[:1] if closed else [])):
            lines.append(' '.join('%.14g' % (v*.001) for v in (*a, *b)))
        lines.append('')
    if name == 'wedge80':        # asymmetric conductor with a re-entrant corner and a thin tail
        add(2, 900, '0 0 0', [(-240, -40), (-180, 70), (-20, 95), (30, 20), (90, 60), (250, 35), (265, 22), (110, -30), (-60, -95)])
        f = 9.5
    elif name == 'twins80':      # two unlike dielectric bodies 4 mm apart, one magnetic and lossy
        add(3, 520, '0 1 0', [(-190, -70), (-200, 40), (-110, 95), (-22, 55), (-20, -60), (-120, -110)])
        add(3, 560, '0 2 0', [(-16, 0), (40, 90), (170, 60), (150, -75), (60, -40)])
        f = 5.2
    else:
        raise KeyError(name)
    lines += ['IBCS_Resistances:', '', 'Dielectrics:', '1 4.2 -0.3 1 0', '2 2.6 -0.05 1.8 -0.2', '']
    return '\n'.join(lines), f


EXTRA = ('wedge80', 'twins80')


def make(ghost, key):
    if key in EXTRA:
        t, f = text(key)
        return build_geometry_snapshot(*parse_geometry(t)), str(ghost), 'meters', f, 1
    import portfolio
    return portfolio.make(ghost, key)
