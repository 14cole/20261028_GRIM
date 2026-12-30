"""Two points of Codex's fifth PO Solver review (R5 and R3), measured again.

slot_and_lip.py CHECKOUT slot [trial]   an edge behind a wall with a slot, and two low steps elsewhere: does a further frequency change its return?
slot_and_lip.py CHECKOUT lip            a solid on a thin shelf, as two touching solids and as one: is the low step found?
"""
import sys
import warnings

import numpy as np

warnings.simplefilter('ignore')
tree, what = sys.argv[1:3]
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import mesh_estimate as m                      # noqa: E402

CORNERS = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
FACES = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6], [1, 2, 6], [1, 6, 5], [0, 4, 7], [0, 7, 3]])
db = lambda f: 10 * np.log10(4 * np.pi * np.maximum(np.abs(f) ** 2, 1e-30))


def box(a, b):
    """Twelve triangles, normals outward; inputs in mm."""
    a, b = np.array(a, float), np.array(b, float)
    return (a + CORNERS * (b - a))[FACES] * .001


def looks(az, el):
    az, el = np.radians(az), np.radians(el)
    return np.stack([np.cos(az) * np.cos(el), np.sin(az) * np.cos(el), np.full(len(az), np.sin(el))], 1) @ m.to_axis_frame(np.eye(3))


def levels(triangles, az, el, ghz, bounces=1):
    body = m.MeshBody(m.MeshShape(m.to_axis_frame(triangles)), bounces=bounces)
    ghz = np.asarray(ghz, float)
    edges = body.edges_at(ghz)
    return db(body.fields(looks(az, el), ghz, workers=1, edges=edges))[..., :2], edges


def with_a_slot(center=16, width=150, half=1., lower=3., upper=5., wall=True):
    """A block, a wall in front of it with a slot at the height of a look 10 degrees up, and two pairs of blocks with a step each."""
    middle = center * np.tan(np.radians(10)) + 3
    parts = [([-100, 0, -50], [0, width, 0]), ([center - 1, 0, -35], [center + 1, width, middle - half]),
             ([-150, 200, -50], [-100, 350, 0]), ([-100, 200, -50], [-50, 350, upper]),
             ([-150, -200, -50], [-100, -50, 0]), ([-100, -200, -50], [-50, -50, lower])]
    if wall:
        parts.append(([center - 1, 0, middle + half], [center + 1, width, 30]))
    return np.concatenate([box(*part) for part in parts])


def each_height_by_itself():
    """The trial: a ray that is free from one height says nothing about the next."""
    import inspect
    import textwrap
    text = textwrap.dedent(inspect.getsource(m.MeshBody._some))
    old = text[text.index('        behind, passed = np.zeros(counted.shape'):text.index('        counted[rows, columns] *= clear')] if '        behind, passed = np.zeros(counted.shape' in text \
        else text[text.index('    behind, passed = np.zeros(counted.shape'):text.index('    counted[rows, columns] *= clear')]
    new = '''    behind, passed = np.zeros(counted.shape, np.int32), np.ones((1, len(k)))
    hidden = np.flatnonzero(~clear)
    if len(hidden) and len(edges.low.height):
        free = np.stack([self._occluder._rays_clear(start[hidden] + 1.01 * height * face[hidden], toward[hidden],
                                                    self._occluder.bias, cancel_check) for height in edges.low.height], axis=1)
        ways, which = np.unique(free, axis=0, return_inverse=True)
        clear[hidden] = free.any(axis=1)
        behind[rows[hidden], columns[hidden]] = which.ravel() + 1
        passed = np.vstack([passed, ways @ edges.low.share @ edges.rungs])
'''
    assert text.count(old) == 1
    space = dict(m.__dict__)
    exec(compile(text.replace(old, new), 'trial', 'exec'), space)
    m.MeshBody._some = space['_some']


if what == 'slot':
    if 'trial' in sys.argv:
        each_height_by_itself()
    az = np.arange(0., 360., 5.)
    for name, triangles, el in (('slot of 2 mm', with_a_slot(), 9.), ('no wall over it', with_a_slot(wall=False), 9.), ('both steps 5 mm', with_a_slot(lower=5.), 9.),
                                ('slot of 1.6 mm', with_a_slot(14, 130, .8), 9.), ('slot of 2.2 mm', with_a_slot(24, 178, 1.1), 10.)):
        for ghz, other in ((3.387, 7.), (3.387, 1.1), (3.4, 7.), (5., 9.)):
            alone, edges = levels(triangles, az, el, [ghz])
            both, more = levels(triangles, az, el, sorted([ghz, other]))
            apart = both[:, sorted([ghz, other]).index(ghz)] - alone[:, 0]
            at = np.unravel_index(np.abs(apart).argmax(), apart.shape)
            deep = alone[:, 0].max(axis=0)[at[1]] - alone[at[0], 0, at[1]]
            print(f'{name:16} {ghz:g} GHz alone and with {other:g}: heights {np.round(edges.low.height * 1000, 2)} and {np.round(more.low.height * 1000, 2)} mm; '
                  f'{(np.abs(apart) > 1e-6).sum():3} of {apart.size} levels differ, {(np.abs(apart) > 3).sum()} by more than 3 dB; '
                  f'most {apart[at]:+.2f} dB at {az[at[0]]:g} deg {("VV", "HH")[at[1]]}, {deep:.0f} dB below the peak', flush=True)
else:
    rng = np.random.default_rng(1)
    az = np.arange(0., 360., 5.)
    for ghz, step, thick in ((3.4, 8.835, 1.), (3.4, 8.835, 40.), (3.4, 5., 1.), (4., 8.7, .65), (4., 8.7, 45.), (2.8, 10., 3.), (2.8, 10., 1.), (2.8, 7.4, 1.), (2.8, 7.4, 3.)):
        low, high, wide = 50., 50. + step, 130.
        thick = min(thick, low)
        apart = np.concatenate([box([-180, 0, low - thick], [0, wide, low]), box([0, 0, 0], [150, wide, high])])
        # the same as one solid: the outline of the two together, pulled along y
        line = np.array([[0, 0], [150, 0], [150, high], [0, high], [0, low], [-180, low], [-180, low - thick], [0, low - thick]] if thick < low
                        else [[0, 0], [150, 0], [150, high], [0, high], [0, low], [-180, low], [-180, 0]], float)
        ears = [(0, 1, 2), (0, 2, 3), (7, 4, 5), (7, 5, 6)] if thick < low else [(0, 1, 2), (0, 2, 3), (6, 0, 4), (6, 4, 5)]
        sides = [np.array([[*line[a], y][0:1] + [y] + [line[a][1]] for a in ear]) for y in (0., wide) for ear in ears]
        skin = []
        for number, ear in enumerate(sides):
            skin.append(ear if number < len(ears) else ear[::-1])
        count = len(line)
        for a in range(count):
            p, q = line[a], line[(a + 1) % count]
            one, two, three, four = [p[0], 0, p[1]], [q[0], 0, q[1]], [q[0], wide, q[1]], [p[0], wide, p[1]]
            skin += [np.array([one, three, two]), np.array([one, four, three])]
        whole = np.array(skin, float) * .001
        joined = m.MeshShape(m.to_axis_frame(whole))
        a, ea = levels(apart, az, 40., [ghz])
        b, eb = levels(whole, az, 40., [ghz])
        limit = 299.792458 / ghz / 10
        rim = lambda e: ((np.abs(e.middle @ m.to_axis_frame(np.eye(3)).T - np.array([0, 0, high]) * .001)[:, [0, 2]] < 1e-9).all(axis=1) * e.length * (e.share @ e.rungs)[:, 0]).sum() * 1000
        off = np.abs(a - b)[:, 0]
        print(f'{ghz:g} GHz, step {step:g} mm (a tenth of the wavelength: {limit:.2f}), shelf {thick:g} mm: rim counted over {rim(ea):6.1f} mm as two solids, {rim(eb):6.1f} mm as one ({joined.open_part_count} open); '
              f'two solids against one: {(off > 3).sum()} of {off.size} levels more than 3 dB apart, median {np.median(off):.2f} dB', flush=True)
