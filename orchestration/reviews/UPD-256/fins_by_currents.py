"""fins_by_currents.py CHECKOUT GHZ [example] [chord=.. span=.. half=.. bevel=.. inner=.. front=.. rear=..] [per=7] [show]: the double reflection between two fins at a right angle, GRIM before and now against currents that radiate from one fin to the other (fins.py by_currents).
"example": two fins of the PO Solver tab's example rocket. Otherwise a beveled fin with these measures in wavelengths. Both ways of bouncing come from the one CHECKOUT (with UPD-256).
fins_by_currents.py CHECKOUT random SEED SECONDS [size=3,12]: random beveled fins, chord and span between these numbers of wavelengths."""
import os
import sys
import time

sys.dont_write_bytecode = True
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
option = lambda name, usual: float(next((a.split('=')[1] for a in sys.argv if a.startswith(name + '=')), usual))
tree = sys.argv[1]
sys.path[:0] = [tree, tree + '/tools/GHOST', here]
from fins import beveled_fin, by_currents, closed                         # noqa: E402
from GRIM_Backend.geometry.surface import read_surface_blocks             # noqa: E402
from GRIM_Backend.po.calculation import mesh_estimate as m                # noqa: E402
from ghost_backend.assembly.line_expansion import _pol_unit_vectors       # noqa: E402

db = lambda f: 20 * np.log10(np.maximum(abs(f), 1e-12)) + 10 * np.log10(4 * np.pi)
mean = lambda x: 10 * np.log10((10 ** (x / 10)).mean(axis=0))


def looks_of(across, along):
    """Between the fins: angles in the plane square to their common line, and from that plane toward the line."""
    a, b = (np.radians(g.ravel()) for g in np.meshgrid(across, along, indexing='ij'))
    return np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], 1)


def compared(first, second, looks, ghz, per):
    """Levels of the double reflection and of everything: by currents, before and now; (look, VV HH)."""
    v, h = _pol_unit_vectors(looks)
    truth = by_currents(first, second, looks, v, h, ghz, per)
    both = np.concatenate([first, second])
    out = {}
    single = None
    for name in ('before', 'now'):
        shape = m.MeshShape(both)
        if name == 'before':
            shape.bounce_normals = shape.corner_normals
        if single is None:
            single = m.MeshBody(shape, bounces=1).fields(looks, [ghz], workers=1)[:, 0, :2]
        out[name] = m.MeshBody(shape, bounces=2).fields(looks, [ghz], workers=1)[:, 0, :2] - single
    return truth, out, single


def told(text, truth, out, single):
    line = []
    for what, add in (('double reflection', 0.), ('with the single one and the edges', single)):
        x = db(truth + add)
        near = x > x.max(axis=0) - 30
        for name in ('before', 'now'):
            y = db(out[name] + add)
            off = abs(y - x)
            line.append(f'{what}, {name}: ' + ', '.join(f'{pol} within 3 dB {(off[near[:, i], i] <= 3).mean():4.0%} mean {mean(y)[i] - mean(x)[i]:+5.1f} dB' for i, pol in enumerate(('VV', 'HH'))))
    print(text + '\n    ' + '\n    '.join(line), flush=True)


if sys.argv[2] == 'random':
    seed, much = int(sys.argv[3]), float(sys.argv[4])
    low, high = (float(x) for x in next((a.split('=')[1] for a in sys.argv if a.startswith('size=')), '3,12').split(','))
    begun, number, rows = time.time(), 0, []
    while time.time() - begun < much:
        rng = np.random.default_rng([seed, number])
        number += 1
        ghz = 3.
        lam = .299792458 / ghz
        chord, span = np.exp(rng.uniform(np.log(low), np.log(high), 2)) * lam
        if not .4 < chord / span < 2.5:
            continue
        bevel = rng.uniform(1.5, 9.5)
        wide = rng.uniform(.1, .4) * chord
        half = wide * np.tan(np.radians(bevel))
        if half > .25 * lam:
            continue
        front, rear = rng.uniform(0., .25, 2) * chord * (rng.random(2) < .6)
        if chord - front - rear < 2.2 * wide:
            continue
        inner = rng.uniform(.2, 1.) * lam
        one = beveled_fin(chord, span, half, bevel, inner, front, rear)
        one[:, :, 2] -= chord / 2
        other = one[:, ::-1][:, :, [1, 0, 2]]
        looks = looks_of(np.arange(15., 76., 15.), np.arange(-40., 41., 4.))
        truth, out, single = compared(one, other, looks, ghz, option('per', 6))
        row = [chord / lam, span / lam, bevel, wide / lam]
        for add in (0., single):
            x = db(truth + add)
            near = x > x.max(axis=0) - 30
            for name in ('before', 'now'):
                y = db(out[name] + add)
                row += [(abs(y - x)[near] <= 3).mean(), np.median(abs(y - x)[near]), abs(mean(y) - mean(x)).max()]
        rows.append(row)
        if 'show' in sys.argv:
            print(f'  {number - 1:4d}: chord {row[0]:4.1f}, span {row[1]:4.1f}, bevel {row[2]:3.1f} deg over {row[3]:3.1f} wavelengths | double within 3 dB before {row[4]:4.0%} now {row[7]:4.0%} | all before {row[10]:4.0%} now {row[13]:4.0%}', flush=True)
    r = np.array(rows)
    print(f'{os.path.basename(tree.rstrip("/"))}, seed {seed}: {len(r)} pairs of fins, chord and span {low:g} to {high:g} wavelengths')
    for text, some in (('all', r[:, 0] > 0), ('bevels narrower than a wavelength', r[:, 3] < 1), ('wider ones', r[:, 3] >= 1)):
        if some.any():
            print(f'  {text:33s} {some.sum():3d}: ' + '; '.join(f'{what} {way}: within 3 dB {r[some, i].mean():.0%}, median off {r[some, i + 1].mean():.2f} dB, mean level off {r[some, i + 2].mean():.2f} dB'
                                                                 for i, (what, way) in zip((4, 7, 10, 13), (('double', 'before'), ('double', 'now'), ('all', 'before'), ('all', 'now')))))
    sys.exit()

ghz = float(sys.argv[2])
lam = .299792458 / ghz
per = option('per', 7)
if 'example' in sys.argv:
    t, block, names = read_surface_blocks(tree + '/GRIM_Backend/po/example/rocket.exo')
    t = t[block == names.index('fins')] * .0254
    middle = t.mean(axis=1)
    # Turned so that the fins stand along the first two axes and the nose points along the third.
    c = np.sqrt(.5)
    turn = np.array([[c, c, 0.], [0., 0., 1.], [c, -c, 0.]]).T @ np.eye(3)
    first, second = (closed(t[(middle[:, 0] > 0) & (np.sign(middle[:, 2]) == side)]) for side in (1, -1))
    to = lambda q: np.stack([(q[..., 0] + q[..., 2]) * c, (q[..., 0] - q[..., 2]) * c, q[..., 1]], axis=-1)
    first, second = to(first), to(second)
    if np.einsum('ij,ij->i', first[:, 0], np.cross(first[:, 1], first[:, 2])).sum() < 0:
        first, second = first[:, ::-1], second[:, ::-1]
    # In the plane of the rocket's axis midway between the fins, as at elevation 0; toward the tail is negative.
    for text, along in (('0 to 60 deg forward of the side', np.arange(0., 61., 1.)), ('10 to 25 deg behind it', np.arange(-25., -9., 1.)), ('25 to 40 deg behind it', np.arange(-40., -24., 1.)), ('40 to 65 deg behind it', np.arange(-65., -39., 1.))):
        told(f'{os.path.basename(tree.rstrip("/"))}, two fins of the example rocket at {ghz:g} GHz, {text}, midway between the fins and 10 deg from there', *compared(first, second, looks_of([45., 55.], along), ghz, per))
else:
    chord, span, half, bevel, inner = (option(name, usual) for name, usual in (('chord', 5.), ('span', 5.), ('half', .1), ('bevel', 5.), ('inner', .3)))
    one = beveled_fin(chord * lam, span * lam, half * lam, bevel, inner * lam, option('front', 0.) * lam, option('rear', 0.) * lam)
    one[:, :, 2] -= chord * lam / 2
    begun = time.time()
    told(f'{os.path.basename(tree.rstrip("/"))}, fins {chord:g} x {span:g} wavelengths, {2 * half:g} thick, bevel {bevel:g} deg', *compared(one, one[:, ::-1][:, :, [1, 0, 2]], looks_of(np.arange(15., 76., 15.), np.arange(-40., 41., 2.5)), ghz, per))
    print(f'    {time.time() - begun:.0f} s')
