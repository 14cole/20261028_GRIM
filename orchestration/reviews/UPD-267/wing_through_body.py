"""wing_through_body.py CHECKOUT [GHZ=1,2,3] [SPAN=1200] [THICK=12] [SHARP] [COATED] [HALVES=MM] [ROWS=N]

A fuselage (tube of 150 mm with an ogive nose, 1.7 m long) and one straight wing, 250 mm deep with a half-round front edge, drawn as ONE solid from
tip to tip through the fuselage, in strips over the whole span. The same wing with a corner on each strip at both sides of the fuselage is the
same body, so both must give the same. HALVES: instead of one solid, each half of the wing as a solid of its own that begins
MM beside the middle of the fuselage. ROWS: one solid, but with N rows of triangles from tip to tip. Elevations 0, 10 and 20, azimuths from the nose to the tail every 2 degrees, PO alone.
"""
import os, sys
tree = os.path.abspath(sys.argv[1]); sys.path[:0] = [tree, tree + '/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation import mesh_estimate as m
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
given = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
SPAN, THICK, CHORD = float(given.get('SPAN', 1200)) / 1e3, float(given.get('THICK', 12)) / 1e3, .25


def volume_out(tri):
    tri = np.array(tri, float); return tri if np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() > 0 else tri[:, ::-1]


def wing(rows, steps=12):
    turn = np.radians(np.linspace(90, 270, steps + 1)); r = THICK / 2
    line = np.concatenate([np.stack([r + r * np.cos(turn), r * np.sin(turn)], 1), [(CHORD, -r), (CHORD, r)]]) if 'SHARP' not in sys.argv else np.array([(0, 0), (3 * THICK, -r), (CHORD, -r), (CHORD, r), (3 * THICK, r)])
    n = len(line); at = lambda i, y: (line[i % n][0], y, line[i % n][1]); out = []
    for a, b in zip(rows, rows[1:]):
        for i in range(n): out += [(at(i, a), at(i + 1, a), at(i + 1, b)), (at(i, a), at(i + 1, b), at(i, b))]
    for i in range(1, n - 1): out += [(at(0, rows[0]), at(i + 1, rows[0]), at(i, rows[0])), (at(0, rows[-1]), at(i, rows[-1]), at(i + 1, rows[-1]))]
    return volume_out(out)


def fuselage(sides=48, radius=.075):
    s = np.linspace(0, 1, 9); nose = np.stack([-.8 + .3 * s, radius * np.sin(np.pi / 2 * s) ** .9], 1); line = np.concatenate([nose, [(.9, radius), (.9, 0.)]])
    turn = np.radians(np.arange(sides + 1) * 360 / sides + 1.7); at = lambda p, a: (p[0], p[1] * np.cos(a), p[1] * np.sin(a)); out = []
    for p, q in zip(line, line[1:]):
        for a, b in zip(turn, turn[1:]):
            if q[1] > 0: out.append((at(p, a), at(q, a), at(q, b)))
            if p[1] > 0: out.append((at(p, a), at(q, b), at(p, b)))
    return volume_out(out)


def tab_levels(field, looks):
    """VV and HH in dBsm as the PO Solver tab writes them, vertical along z. The solver's own two are those about the tab's y axis."""
    own, tab = [p @ frame.T for p in _pol_unit_vectors(looks)], _pol_unit_vectors(looks @ frame.T); turn = np.array([[(a * b).sum(1) for b in tab] for a in own])
    both = np.einsum('ain,nab,bin->ni', turn, field[:, [0, 2, 2, 1]].reshape(-1, 2, 2), turn); return 20 * np.log10(np.abs(both) + 1e-12) + 10 * np.log10(4 * np.pi)


frame = m.to_axis_frame(np.eye(3)); end = SPAN / 2; az = np.radians(np.arange(0, 181, 2.))
bodies = [np.concatenate([fuselage(), wing(rows)]) for rows in ((-end, end), (-end, -.075, .075, end))]
if 'HALVES' in given: inner = float(given['HALVES']) / 1e3; bodies[0] = np.concatenate([fuselage(), wing((-end, -inner)), wing((inner, end))])
if 'ROWS' in given: bodies[0] = np.concatenate([fuselage(), wing(np.linspace(-end, end, int(given['ROWS']) + 1))])
coat = dict(impedance=np.array([[0.3 + .1j]] )) if 'COATED' in sys.argv else {}
shapes = [m.MeshShape(m.to_axis_frame(t), **({'skin': np.ones(len(t), int)} if coat else {})) for t in bodies]; meshes = [m.MeshBody(s, bounces=1) for s in shapes]
drawn = 'halves' if 'HALVES' in given else given.get('ROWS', 'one') + ' piece' + 's' * ('ROWS' in given)
for ghz in map(float, given.get('GHZ', '1,2,3').split(',')):
    strength = []
    for b in meshes:
        e = b.edges_at(np.array([ghz])); at, along, share = e.middle @ frame.T, e.along @ frame.T, (e.share @ e.rungs)[:, 0]
        front = (np.abs(at[:, 0]) < THICK) & (np.abs(at[:, 1]) > .08) & (np.abs(along[:, 1]) > .99); strength.append(share[front] @ e.length[front] / (SPAN - .16))
    over = np.zeros(2, int); seen = np.zeros(2, int); most = np.zeros(2); where = [None, None]
    for el in (0., 10., 20.):
        c, s = np.cos(np.radians(el)), np.sin(np.radians(el)); looks = np.stack([-np.cos(az) * c, np.sin(az) * c, np.full(len(az), s)], 1) @ frame
        one, two = (tab_levels(b.fields(looks, [ghz], workers=1, **coat)[:, 0], looks) for b in meshes)
        for k in (0, 1):
            here = np.maximum(one, two)[:, k] > max(one[:, k].max(), two[:, k].max()) - 40; far = np.where(here, np.abs(one - two)[:, k], 0)
            over[k] += (far > 3).sum(); seen[k] += here.sum()
            if far.max() > most[k]: most[k], where[k] = far.max(), (el, np.degrees(az[far.argmax()]), one[far.argmax(), k], two[far.argmax(), k])
    print(f'{os.path.basename(tree):6s} {ghz:g} GHz: front edge counts {strength[0]:.2f} in {drawn}, {strength[1]:.2f} with corners; ' + '; '.join(
        f'{p} over 3 dB apart in {over[k]} of {seen[k]} looks, at most {most[k]:.1f} dB' + (f' (elevation {where[k][0]:g}, {where[k][1]:.0f} degrees off the nose: {where[k][2]:.1f} and {where[k][3]:.1f} dBsm)' if where[k] else '') for k, p in enumerate(('VV', 'HH'))))
