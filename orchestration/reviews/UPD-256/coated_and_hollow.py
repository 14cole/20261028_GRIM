"""coated_and_hollow.py CHECKOUT GHZ [coated|hollow|rocket ...]: does the answer still depend on the mesh, for coated bodies and hollow round walls?
Each body as drawn and with every triangle cut in four; the body stays exactly the same, so the levels should too. "before" takes the directions that main takes (corner_normals), "now" those of UPD-256, both from the one CHECKOUT.
rocket: the PO Solver tab's example rocket, bare. coated: the same with an absorbing coating of (150 + 60j) ohm all over. hollow: a round duct, open in front, closed at the rear, its rings unevenly spaced.
For the duct also: against the same duct drawn with 144 sides and even rings, which is close to the round one."""
import sys
import time

sys.dont_write_bytecode = True
import numpy as np

tree, ghz, asked = sys.argv[1], float(sys.argv[2]), sys.argv[3:] or ['rocket', 'coated', 'hollow']
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.geometry.surface import read_surface_blocks             # noqa: E402
from GRIM_Backend.po.calculation import mesh_estimate as m                # noqa: E402
from ghost_backend.assembly.fields import radar_frame_basis               # noqa: E402

OHM = 376.730313668


def cut(t):
    a, b, c = t.transpose(1, 0, 2)
    d, e, f = (a + b) / 2, (b + c) / 2, (c + a) / 2
    return np.vstack([np.stack(p, axis=1) for p in ((a, d, f), (b, e, d), (c, f, e), (d, e, f))])


def level(t, look, basis, old, coated):
    shape = m.MeshShape(m.to_axis_frame(t), skin=np.ones(len(t), int)) if coated else m.MeshShape(m.to_axis_frame(t))
    if old:
        shape.bounce_normals = shape.corner_normals
    more = dict(impedance=np.array([[(150 + 60j) / OHM]])) if coated else {}
    x = m.MeshBody(shape, bounces=None).fields(look, [ghz], workers=1, **more)[:, 0]
    f = np.einsum('nai,nab,nbj->nij', basis, x[:, [0, 2, 2, 1]].reshape(-1, 2, 2), basis).reshape(-1, 4)[:, [0, 3]]
    return 10 * np.log10(4 * np.pi * abs(f) ** 2 + 1e-30)


def told(name, x, y):
    """How far two meshes of one body are apart, by levels below the peak."""
    below, apart = y.max(axis=0) - y, abs(x - y)
    return f'{name}: ' + ', '.join(f'{low}-{high} dB below the peak: median {np.median(apart[(below >= low) & (below < high)]):.2f} dB, over 1 dB {(apart[(below >= low) & (below < high)] > 1).mean():.0%}, over 3 dB {(apart[(below >= low) & (below < high)] > 3).mean():.0%}'
                                  for low, high in ((0, 30), (30, 45)) if ((below >= low) & (below < high)).any())


def duct(rings, sides, radius=.05, wall=.004):
    """Open at y = +, closed at the rear, with a wall; rings at these places along y."""
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = lambda r, y: np.stack([r * np.cos(a), np.full(sides, y), r * np.sin(a)], 1)
    line = [(0., rings[0])] + [(radius, y) for y in rings] + [(radius + wall, y) for y in rings[::-1]] + [(radius + wall, rings[0] - wall), (0., rings[0] - wall)]
    out = []
    for (r0, y0), (r1, y1) in zip(line[:-1], line[1:]):
        p, q = ring(r0, y0), ring(r1, y1)
        p1, q1 = np.roll(p, -1, 0), np.roll(q, -1, 0)
        if r1 > 0:
            out.append(np.stack([p, q, q1], 1))
        if r0 > 0:
            out.append(np.stack([p, q1, p1], 1))
    t = np.concatenate(out)
    return t if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else t[:, ::-1]


for body in asked:
    begun = time.time()
    if body in ('rocket', 'coated'):
        t = read_surface_blocks(tree + '/GRIM_Backend/po/example/rocket.exo')[0] * .0254
        look, basis = radar_frame_basis(np.arange(-90., 270., 2.), [0., 10.], 90)
        for old in (True, False):
            x, y = (level(some, look, basis, old, body == 'coated') for some in (t, cut(t)))
            print(f'example rocket{", coated" if body == "coated" else ""}, {ghz:g} GHz, {"before" if old else "now":6s}', told('as drawn against every triangle cut in four', x, y), flush=True)
    else:
        rng = np.random.default_rng(5)
        look, basis = radar_frame_basis(90. + np.arange(-60., 60.1, 2.), [0.], 90)
        for sides in (24, 48):
            uneven = np.concatenate([[0.], np.sort(rng.uniform(.02, .28, 6)), [.3]])
            t, fine = duct(uneven, sides), duct(np.linspace(0, .3, 25), 144)
            exact = level(fine, look, basis, False, False)
            for old in (True, False):
                x, y = (level(some, look, basis, old, False) for some in (t, cut(t)))
                print(f'duct with {sides} sides and uneven rings, {ghz:g} GHz, {"before" if old else "now":6s}', told('as drawn against cut in four', x, y), '|', told('against 144 sides', x, exact), flush=True)
    print(f'  {time.time() - begun:.0f} s', flush=True)
