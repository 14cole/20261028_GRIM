"""covered_middle.py CHECKOUT [GHZ=1.5] [ROUND=3] [levels]

A plate 300 x 1000 x 6 mm whose front edge is a half round (ROUND = 0: square), drawn in strips over the whole span, and a pod drawn as a solid of
its own that covers the front edge at one place. How much of the edge counts, beside the pod and in all? In main the rounding's strength was judged
at the middle of the span only, so a pod there took all of it. ``levels``: the looks against the same plate with one more corner on the span.
"""
import os, sys
tree = os.path.abspath(sys.argv[1]); sys.path[:0] = [tree, tree + '/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation import mesh_estimate as m
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
given = dict(a.split('=') for a in sys.argv[2:] if '=' in a); GHZ, ROUND = float(given.get('GHZ', 1.5)), float(given.get('ROUND', 3)) / 1e3
SPAN, CHORD, THICK = 1., .3, .006


def outline():
    """x, z of the plate's cross-section, counterclockwise seen from -y; the front is at x = 0."""
    if not ROUND: return np.array([(0, -THICK / 2), (CHORD, -THICK / 2), (CHORD, THICK / 2), (0, THICK / 2)])
    turn = np.radians(np.linspace(90, 270, 13)); front = np.stack([ROUND + ROUND * np.cos(turn), ROUND * np.sin(turn)], 1)
    return np.concatenate([front, [(CHORD, -ROUND), (CHORD, ROUND)]])


def extruded(line, rows):
    out, n = [], len(line); at = lambda i, y: np.array([line[i % n][0], y, line[i % n][1]])
    for a, b in zip(rows, rows[1:]):
        for i in range(n): out += [(at(i, a), at(i + 1, a), at(i + 1, b)), (at(i, a), at(i + 1, b), at(i, b))]
    for i in range(1, n - 1): out += [(at(0, rows[0]), at(i + 1, rows[0]), at(i, rows[0])), (at(0, rows[-1]), at(i, rows[-1]), at(i + 1, rows[-1]))]
    out = np.array(out); volume = np.einsum('ij,ij->i', out[:, 0], np.cross(out[:, 1], out[:, 2])).sum()
    return out if volume > 0 else out[:, ::-1]


def box(low, high):
    line = np.array([(low[0], low[2]), (high[0], low[2]), (high[0], high[2]), (low[0], high[2])]); return extruded(line, [low[1], high[1]])


def body(at, rows=(-SPAN / 2, SPAN / 2), apart=True):
    parts = [extruded(outline(), list(rows))]
    if at is not None: parts.append(box((-.010, at - .010, -.030), (.012, at + .010, .030)))
    return np.concatenate(parts)


frame = m.to_axis_frame(np.eye(3))

def tab_levels(field, looks):
    """VV and HH in dBsm as the PO Solver tab writes them, vertical along z. The solver's own two are those about the tab's y axis."""
    own, tab = [p @ frame.T for p in _pol_unit_vectors(looks)], _pol_unit_vectors(looks @ frame.T); turn = np.array([[(a * b).sum(1) for b in tab] for a in own])
    both = np.einsum('ain,nab,bin->ni', turn, field[:, [0, 2, 2, 1]].reshape(-1, 2, 2), turn); return 20 * np.log10(np.abs(both) + 1e-12) + 10 * np.log10(4 * np.pi)


def told(triangles):
    """Strength of the front edge: over its whole length, and at the places along it."""
    b = m.MeshBody(m.MeshShape(m.to_axis_frame(triangles)), bounces=1); e = b.edges_at(np.array([GHZ])); turn = m.to_axis_frame(np.eye(3)).T
    middle, along, share = e.middle @ turn, e.along @ turn, (e.share @ e.rungs)[:, 0]
    front = (np.abs(middle[:, 0]) < .004) & (np.abs(middle[:, 2]) < .0045) & (np.abs(along[:, 1]) > .99)
    places = np.linspace(-.45, .45, 10); counted = []
    for y in places:
        here = front & (np.abs(middle[:, 1] - y) <= .5 * e.length); counted.append(share[here].sum() / (1 if ROUND else 2))
    return share[front] @ e.length[front] / SPAN / (1 if ROUND else 2), counted


print(f'{os.path.basename(tree)}, {GHZ:g} GHz, front edge {"round, " + format(1e3 * ROUND, "g") + " mm" if ROUND else "square"}: strength of the edge in all, and at ten places from -450 to 450 mm')
for name, at in (('no pod', None), ('pod at the middle', 0.), ('pod 60 mm beside it', .06), ('pod at a quarter', .25)):
    whole, places = told(body(at)); print(f'  {name:22s} {whole:5.2f}   ' + ' '.join(f'{p:4.2f}' for p in places))
if 'levels' in sys.argv:
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    az = np.radians(np.arange(0., 181., 3.)); worst = {}
    for name, at in (('pod at the middle', 0.), ('pod 60 mm beside it', .06), ('pod at a quarter', .25)):
        for el in (0., 15.):
            c, s = np.cos(np.radians(el)), np.sin(np.radians(el)); looks = np.stack([np.cos(np.pi - az) * c, np.sin(np.pi - az) * c, np.full(len(az), s)], 1) @ m.to_axis_frame(np.eye(3))
            one, two = (tab_levels(MeshBody(MeshShape(m.to_axis_frame(body(at, rows))), bounces=1).fields(looks, [GHZ], workers=1)[:, 0], looks)
                        for rows in ((-SPAN / 2, SPAN / 2), (-SPAN / 2, -.21, .17, SPAN / 2)))
            seen = two > two.max(0) - 40
            print(f'  {name:22s} elevation {el:2g}: levels over 3 dB apart ' + ', '.join(f'{p} {(np.abs(one - two)[:, k] > 3)[seen[:, k]].sum()} of {seen[:, k].sum()}, at most {np.abs(one - two)[:, k][seen[:, k]].max():.1f} dB' for k, p in enumerate(('VV', 'HH'))))
