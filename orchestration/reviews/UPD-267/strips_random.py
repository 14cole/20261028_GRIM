"""strips_random.py CHECKOUT SEED COUNT [GHZ=1,3] [coated] [show] [ONLY=NUMBER,...]

Random vehicles whose parts are solids of their own: a tube with a nose, one straight wing from tip to tip through it, at any height and not always in
the middle, and up to three pods on, under or around the wing's edges. The wing's front edge is round, its rear edge round or square, and all its
strips go from tip to tip. The answer is the same vehicle with 90 corners along each strip, so that every short piece of an edge is judged by itself.
Printed: levels within 30 dB of the peak that are more than 3 dB apart, how much of the edges counts, and the worst vehicles. PO without bounces.
ONLY: just these vehicles, with their sizes and each level that is more than 3 dB apart.
"""
import os, sys, time
tree = os.path.abspath(sys.argv[1]); sys.path[:0] = [tree, tree + '/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation import mesh_estimate as m
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
given = dict(a.split('=') for a in sys.argv[2:] if '=' in a); rng = np.random.default_rng(int(sys.argv[2])); GHZ = np.array([float(x) for x in given.get('GHZ', '1,3').split(',')])


def out(tri):
    tri = np.array(tri, float); tri = tri[np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) > 1e-15]
    return tri if np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() > 0 else tri[:, ::-1]


def extruded(line, rows):
    """A cross-section (x, z), drawn along y through these rows."""
    n = len(line); a = np.array([[(p[0], y, p[1]) for p in line] for y in rows]); k = np.roll(np.arange(n), -1)
    sides = [np.concatenate([np.stack([one, one[k], two[k]], 1), np.stack([one, two[k], two], 1)]) for one, two in zip(a, a[1:])]
    middle = np.mean(line, 0); ends = [np.stack([np.tile([middle[0], y, middle[1]], (n, 1)), r[k] if turn else r, r if turn else r[k]], 1) for y, r, turn in ((rows[0], a[0], 1), (rows[-1], a[-1], 0))]
    return out(np.concatenate([*sides, *ends]))


def tube(radius, front, back, nose, sides):
    s = np.linspace(0, 1, 7); line = [(front + nose * a, radius * np.sin(np.pi / 2 * a)) for a in s] + [(back, radius), (back, 0.)]
    turn = 2 * np.pi * np.arange(sides + 1) / sides + rng.uniform(0, 1); at = lambda p, a: (p[0], p[1] * np.cos(a), p[1] * np.sin(a)); tri = []
    for p, q in zip(line, line[1:]):
        for a, b in zip(turn, turn[1:]): tri += [(at(p, a), at(q, a), at(q, b)), (at(p, a), at(q, b), at(p, b))]
    return out(tri)


def tab_levels(field, looks):
    """VV and HH in dBsm as the PO Solver tab writes them, vertical along z. The solver's own two are those about the tab's y axis."""
    own, tab = [p @ frame.T for p in _pol_unit_vectors(looks)], _pol_unit_vectors(looks @ frame.T); turn = np.array([[(a * b).sum(1) for b in tab] for a in own])
    both = np.einsum('ain,nab,bin->ni', turn, field[:, [0, 2, 2, 1]].reshape(-1, 2, 2), turn); return 20 * np.log10(np.abs(both) + 1e-12) + 10 * np.log10(4 * np.pi)


frame = m.to_axis_frame(np.eye(3)); az = np.radians(np.arange(0, 181, 3.)); total = np.zeros((2, 2, 2), int); worst = []; begun = time.time()
for number in range(int(sys.argv[3])):
    span, chord, thick, radius = rng.uniform(.5, 1.6), rng.uniform(.1, .4), 10 ** rng.uniform(np.log10(.004), np.log10(.03)), rng.uniform(.03, .12)
    r, deep, steps = thick / 2, rng.choice([1., 1., 2.5]) * thick / 2, int(rng.choice([6, 10, 16])); turn = np.radians(np.linspace(90, 270, steps + 1))
    line = np.stack([deep + deep * np.cos(turn), r * np.sin(turn)], 1); square = rng.random() < .5
    line = np.concatenate([line, [(chord, -r), (chord, r)] if square else np.stack([chord - deep - deep * np.cos(turn), -r * np.sin(turn)], 1)])
    height, shift = rng.uniform(-.8, .8) * radius, 0. if rng.random() < .5 else rng.uniform(-.3, .3) * span
    low, high = shift - span / 2, shift + span / 2; others = [tube(radius, -.5 * span - chord, chord + rng.uniform(.1, .6), rng.uniform(1.5, 5) * radius, int(rng.choice([24, 48])))]
    for _ in range(rng.integers(0, 4)):
        y, w, x, l = rng.uniform(low + .05, high - .05), rng.uniform(.01, .06), rng.uniform(-.5, 1.) * chord, rng.uniform(.05, .3); h = rng.uniform(.01, .06)
        z = {0: 0., 1: -(r + h), 2: r + h}[int(rng.integers(0, 3))]; others.append(extruded(np.array([(x, z - h), (x + l, z - h), (x + l, z + h), (x, z + h)]), [y - w / 2, y + w / 2]))
    if 'ONLY' in given and str(number) not in given['ONLY'].split(','): continue
    line = line + [0., height]; others[1:] = [t + [0, 0, height] for t in others[1:]]
    fields, strength = [], []
    for rows in ([low, high], np.linspace(low, high, 91)):
        w = extruded(line, rows); t = np.concatenate([w, *others]); skin = dict(skin=np.ones(len(t), int)) if 'coated' in sys.argv else {}; coat = dict(impedance=np.tile([[.3 + .1j]], (1, len(GHZ)))) if skin else {}
        b = m.MeshBody(m.MeshShape(m.to_axis_frame(t), **skin), bounces=1); e = b.edges_at(GHZ); at, along = e.middle @ frame.T, e.along @ frame.T
        edge = (np.abs(at[:, 2] - height) < 1.2 * r) & (np.abs(along[:, 1]) > .99) & ((at[:, 0] < 2.2 * deep) & (at[:, 0] > -1e-3) | (at[:, 0] > chord - 2.2 * deep) & (at[:, 0] < chord + 1e-3)); strength.append((e.length[edge, None] * (e.share @ e.rungs)[edge]).sum(0) / span)
        looks = np.concatenate([np.stack([-np.cos(az) * np.cos(q), np.sin(az) * np.cos(q), np.full(len(az), np.sin(q))], 1) for q in np.radians([0., 15.])]) @ frame
        found = b.fields(looks, GHZ, workers=1, **coat); fields.append(np.stack([tab_levels(found[:, k], looks) for k in range(len(GHZ))], 1))
    one, two = fields; seen = np.maximum(one, two) > np.maximum(one, two).max(0) - 30; apart = np.where(seen, np.abs(one - two), 0)
    if 'ONLY' in given:
        print(f'number {number}: span {1e3 * span:.0f}, chord {1e3 * chord:.0f}, {1e3 * thick:.1f} thick, front {1e3 * deep:.1f} deep in {steps} steps, rear {"square" if square else "round"}, {1e3 * height:.0f} above the axis, {1e3 * shift:.0f} to the side, tube {2e3 * radius:.0f} across (mm)')
        for o in others[1:]: print('   pod from', *(f'{1e3 * x:.1f}' for x in o.min((0, 1)) - [0, 0, height]), 'to', *(f'{1e3 * x:.1f}' for x in o.max((0, 1)) - [0, 0, height]))
        for i, k, p in zip(*np.nonzero(apart > 3)): print(f'   {("VV", "HH")[p]} {GHZ[k]:g} GHz, elevation {15 * (i // len(az))}, {np.degrees(az[i % len(az)]):.0f} off the nose: {one[i, k, p]:.1f} and {two[i, k, p]:.1f} dBsm, the peak {np.maximum(one, two)[:, k, p].max():.1f}')
    total[0] += (apart > 3).sum(0); total[1] += seen.sum(0); worst.append((apart.max(), number, (apart > 3).sum(), strength[0], strength[1], len(others) - 1, shift / span))
worst.sort(key=lambda x: -x[0])
print(f'{os.path.basename(tree)}, seed {sys.argv[2]}, {len(worst)} vehicles{", coated" if "coated" in sys.argv else ""}: levels over 3 dB apart ' + ', '.join(f'{p} {g:g} GHz {total[0][i][k]} of {total[1][i][k]}' for i, g in enumerate(GHZ) for k, p in enumerate(('VV', 'HH'))) + f'; {time.time() - begun:.0f} s')
short = [w for w in worst if (np.abs(w[3] - w[4]) > .1).any()]; print(f'   edges whose strength is more than 0.1 off: {len(short)} vehicles')
for w in worst[:len(worst) if 'show' in sys.argv else 4]: print(f'   number {w[1]:3d}: up to {w[0]:4.1f} dB, {w[2]:3d} levels; the edges count ' + ', '.join(f'{a:.2f} instead of {b:.2f} at {g:g} GHz' for a, b, g in zip(w[3], w[4], GHZ)) + f'; {w[5]} pods, wing {100 * w[6]:.0f}% to the side')
