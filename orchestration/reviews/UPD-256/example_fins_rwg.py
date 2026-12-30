"""example_fins_rwg.py CHECKOUT RWG_SO GHZ OUT.npz [per=7] [threads=1] [fins=2] [step=2]: fins of the PO Solver tab's example rocket, alone, against a full-wave solution.
Full wave: RWG method of moments written for these reviews (EFIE, bare metal), not part of GRIM. RWG_SO is its compiled library (source: orchestration/cross_review/results/fifth_round/scripts/po/rwg.c).
The two fins on one side of the rocket stand at a right angle to each other. The PO mesh is the example's own; the full-wave mesh has edges of at most 1/PER wavelength.
Both ways of bouncing come from the one CHECKOUT (with UPD-256): "before" takes the directions that main takes (corner_normals), "now" the new ones (bounce_normals).
example_fins_rwg.py show OUT.npz: by degrees off the nose, how far PO is from full wave."""
import os
import shutil
import sys
import tempfile
import time

sys.dont_write_bytecode = True
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
option = lambda name, usual: float(next((a.split('=')[1] for a in sys.argv if a.startswith(name + '=')), usual))


def show(path):
    data = np.load(path)
    off, exact = data['off'], data['exact']
    print(f'{os.path.basename(path)}: {float(data["ghz"]):g} GHz, {int(data["unknowns"])} unknowns, elevations {data["elevations"]}; PO less full wave')
    mean = lambda x: 10 * np.log10((10 ** (x / 10)).mean())
    for name in ('before', 'now', 'none'):
        line = []
        for low, high in ((0, 60), (60, 85), (85, 95), (95, 115), (115, 130), (130, 181), (0, 181)):
            some = (off >= low) & (off < high)
            for p, pol in enumerate(('VV', 'HH')):
                x, y = data[name][some][..., p].ravel(), exact[some][..., p].ravel()
                line.append(f'{low}-{high} {pol}: {mean(x) - mean(y):+5.1f} ({(abs(x - y) <= 3).mean():4.0%})')
        print(f'  {name:7s} ' + ' '.join(line))
    print('  (mean level PO less full wave in dB; in brackets the share of looks within 3 dB)')


if sys.argv[1] == 'show':
    for path in sys.argv[2:]:
        show(path)
    sys.exit()

tree, library, ghz, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.geometry.surface import read_surface_blocks             # noqa: E402
from GRIM_Backend.po.calculation import mesh_estimate as m                # noqa: E402
from ghost_backend.assembly.fields import radar_frame_basis               # noqa: E402

lam = .299792458 / ghz
t, block, names = read_surface_blocks(tree + '/GRIM_Backend/po/example/rocket.exo')
t = t[block == names.index('fins')] * .0254
middle = t.mean(axis=1)
near = middle[:, 0] > 0 if option('fins', 2) == 2 else (middle[:, 0] > 0) & (middle[:, 2] > 0)
t = t[near]


def closed(t):
    """The fins are open where they stand on the body: a lid on each of these openings."""
    points, corner = np.unique(np.round(t.reshape(-1, 3), 9), axis=0, return_inverse=True)
    corner = corner.reshape(-1, 3)
    sides = np.stack([corner, corner[:, [1, 2, 0]]], axis=2).reshape(-1, 2)
    known = {tuple(side) for side in sides}
    follows = {b: a for a, b in known if (b, a) not in known}                    # the other way around
    lids = []
    while follows:
        ring = [next(iter(follows))]
        while ring[-1] in follows:
            ring.append(follows.pop(ring[-1]))
        ring = points[ring[:-1]]
        lids += [(ring.mean(axis=0), a, b) for a, b in zip(ring, np.roll(ring, -1, axis=0))]
    return np.concatenate([t, np.array(lids).reshape(-1, 3, 3)])


t = closed(t)


def refined(t, longest):
    """Every side longer than ``longest`` cut in two, until there is none; neighbors stay joined."""
    points, corner = np.unique(np.round(t.reshape(-1, 3), 9), axis=0, return_inverse=True)
    corner = corner.reshape(-1, 3)
    while True:
        side = np.sort(np.stack([corner, corner[:, [1, 2, 0]]], axis=2), axis=2)                     # from corner i to i + 1
        pairs, which = np.unique(side.reshape(-1, 2), axis=0, return_inverse=True)
        which = which.reshape(-1, 3)
        length = np.linalg.norm(points[pairs[:, 0]] - points[pairs[:, 1]], axis=1)
        # The longest side of a triangle goes first, which keeps the triangles from getting thin.
        cut = np.zeros(len(pairs), bool)
        longest_side = np.argmax(length[which], axis=1)
        chosen = which[np.arange(len(which)), longest_side]
        cut[chosen[length[chosen] > longest]] = True
        if not cut.any():
            return points[corner]
        number = np.full(len(pairs), -1)
        number[cut] = len(points) + np.arange(cut.sum())
        points = np.concatenate([points, .5 * (points[pairs[cut, 0]] + points[pairs[cut, 1]])])
        new = []
        for c, w, first in zip(corner, which, longest_side):
            # Turned so that the longest side comes first.
            a, b, d = np.roll(c, -first)
            mid = number[np.roll(w, -first)]
            if mid[0] < 0:
                rest = [(a, b, d)] if mid[1] < 0 and mid[2] < 0 else None
                if rest is None:
                    # Only another side is cut: from its middle to the opposite corner.
                    if mid[1] >= 0 and mid[2] < 0:
                        rest = [(a, b, mid[1]), (a, mid[1], d)]
                    elif mid[2] >= 0 and mid[1] < 0:
                        rest = [(a, b, mid[2]), (mid[2], b, d)]
                    else:
                        rest = [(a, b, mid[1]), (a, mid[1], mid[2]), (mid[2], mid[1], d)]
                new += rest
                continue
            one = [(mid[0], b, d)] if mid[1] < 0 else [(mid[0], b, mid[1]), (mid[0], mid[1], d)]
            two = [(a, mid[0], d)] if mid[2] < 0 else [(a, mid[0], mid[2]), (mid[2], mid[0], d)]
            new += one + two
        corner = np.array(new)


fine = refined(t, lam / option('per', 7))
off = np.arange(0., 180.1, option('step', 2))
elevations = [0., 10.]
look, basis = radar_frame_basis(90. - off, elevations, 90)                    # the nose points at +y, the fins stand toward +x


def level(x):
    jones = x[:, [0, 2, 2, 1]].reshape(len(look), 2, 2)
    f = np.einsum('nai,nab,nbj->nij', basis, jones, basis).reshape(len(off), len(elevations), 4)[..., [0, 3]]
    return 10 * np.log10(4 * np.pi * abs(f) ** 2 + 1e-30)


found = {}
for name, bounces in (('before', None), ('now', None), ('none', 1)):
    shape = m.MeshShape(m.to_axis_frame(t))
    if name == 'before':
        shape.bounce_normals = shape.corner_normals
    found[name] = level(m.MeshBody(shape, bounces=bounces).fields(look, [ghz], workers=1)[:, 0])
with tempfile.TemporaryDirectory() as folder:
    shutil.copy(library, os.path.join(folder, 'rwg.so'))
    shutil.copy(os.path.join(here, '..', '..', 'cross_review', 'results', 'fifth_round', 'scripts', 'po', 'mom.py'), folder)
    sys.path.insert(0, folder)
    from mom import Mom
    begun = time.time()
    solver = Mom(m.to_axis_frame(fine), ghz, threads=int(option('threads', 1)), most=12000)
    axis = np.eye(3)
    # Fields for the axis frame's own pair of polarizations, then turned as GRIM turns its own.
    from ghost_backend.assembly.line_expansion import _pol_unit_vectors
    v, h = _pol_unit_vectors(look)
    a, b = solver.rhs(look, v), solver.rhs(look, h)
    from scipy.linalg import lu_solve
    x, y = lu_solve(solver.lu, a), lu_solve(solver.lu, b)
    fields = -np.stack([(a * x).sum(0), (b * y).sum(0), (b * x).sum(0)], 1) / (4 * np.pi)
    exact = level(fields)
    print(f'{ghz:g} GHz: {len(t)} -> {len(fine)} triangles, {solver.N} unknowns, {solver.open} open sides, {time.time() - begun:.0f} s', flush=True)
np.savez(out, off=off, elevations=elevations, ghz=ghz, unknowns=solver.N, exact=exact, **found)
show(out)
