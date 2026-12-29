"""The estimate of a long unswept wing seen from the front, against GHOST's exact 2-D solution of its section: unswept_wing.py CHECKOUT [GHZ]

Not about the rim. It answers how far the estimate is off for a wing alone, for the comparisons with full-wave solutions of bodies with wings. The
wing is 2 m wide in span, so that its ends count little, and the level is given for 1 m of span. Bare metal, without bounces, seen from
0 to 10 degrees above the plane of the wing. VV has its field square to the wing, HH along its front edge. Then the same wings with their front
edge drawn sharp, that is without the points of its first 2 percent, against the same exact solution of the round edge. Half a minute.
"""
import math
import os
import sys
import tempfile
import warnings
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root / 'tools/GHOST'), str(root)]
import numpy as np

INCH, SPAN = .0254, 2.
ANGLES = [0., 1., 2., 3., 5., 10.]


def airfoil(chord, thick, count=60):
    """Round front edge at +x, sharp rear edge. Points from the rear edge over the top to the front and back below, in inches."""
    c = (1 - np.cos(np.linspace(0, np.pi, count + 1))) / 2
    half = 5 * thick * chord * (.2969 * np.sqrt(c) - .126 * c - .3516 * c ** 2 + .2843 * c ** 3 - .1036 * c ** 4)
    top, low = np.stack([chord * (.5 - c), half], 1), np.stack([chord * (.5 - c), -half], 1)
    return np.concatenate([top[::-1], low[1:]])


def sharp(section, chord, part=.02):
    """The same section with a sharp front edge: straight from its foremost point to this part of the chord."""
    return section[[abs(x - section[:, 0].max()) < 1e-9 or .5 - x / chord >= part for x in section[:, 0]]]


def slab(chord, thick):
    """A plate of even thickness with a round front edge and a blunt rear edge."""
    h, turn = thick * chord / 2, np.radians(np.linspace(90, -90, 19))
    front = np.stack([chord / 2 - h + h * np.cos(turn), h * np.sin(turn)], 1)
    return np.concatenate([[[-chord / 2, h]], front, [[-chord / 2, -h], [-chord / 2, h]]])


def exact(section, ghz):
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    text = 'title: wing\nsegment: wing 2\nproperties: 2 -20 0 0 0\n' + ''.join(
        f'{a[0] * INCH:.12g} {a[1] * INCH:.12g} {b[0] * INCH:.12g} {b[1] * INCH:.12g}\n' for a, b in zip(section, section[1:])) + 'IBCS_Resistances:\nDielectrics:\n'
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'wing.geo'
        path.write_text(text)
        snapshot = load_geometry_snapshot(str(path), {})
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        solved = solve_monostatic_rcs_2d(snapshot[0] if isinstance(snapshot, tuple) else snapshot, [ghz], ANGLES, geometry_units='meters')
    wide = 10 * math.log10(2 * ghz / .299792458)                                      # from an echo width to the echo area of 1 m of span
    return [np.array([row['rcs_db'] for row in solved['co_solved_samples'][pol]]) + wide for pol in ('VV', 'HH')]


def wing(section):
    """Straight strips from end to end, and flat ends."""
    p = section * INCH
    near, far = (np.stack([p[:, 0], np.full(len(p), y), p[:, 1]], 1) for y in (-SPAN / 2, SPAN / 2))
    middle, out = p[:-1].mean(0), []
    for i in range(len(p) - 1):
        out += [(near[i], near[i + 1], far[i + 1]), (near[i], far[i + 1], far[i])]
        out += [((middle[0], -SPAN / 2, middle[1]), near[i + 1], near[i]), ((middle[0], SPAN / 2, middle[1]), far[i], far[i + 1])]
    out = np.array(out)
    return out[np.linalg.norm(np.cross(out[:, 1] - out[:, 0], out[:, 2] - out[:, 0]), axis=1) > 1e-12]


if __name__ == '__main__':
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    ghz = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
    up = np.radians(ANGLES)
    looks = np.stack([np.cos(up), 0 * up, np.sin(up)], 1)
    print(f'{ghz:g} GHz, 1 m of span, at {", ".join(f"{angle:g}" for angle in ANGLES)} degrees above the wing: exact level in dBsm | estimate less exact in dB')
    for name, section, chord in (('airfoil 16 in, 12% thick', airfoil(16, .12), 16), ('airfoil 16 in, 6% thick', airfoil(16, .06), 16),
                                 ('airfoil 12 in, 4% thick', airfoil(12, .04), 12), ('plate 16 in, 2% thick, blunt', slab(16, .02), 0), ('plate 12 in, 4% thick, blunt', slab(12, .04), 0)):
        right = exact(section, ghz)
        for how, drawn in (('', section), (', drawn sharp', sharp(section, chord) if chord else None)):
            if drawn is None:
                continue
            field = np.abs(MeshBody(MeshShape(wing(drawn)), bounces=1).fields(looks, [ghz], workers=1)[:, 0, :2])
            for k, pol in enumerate(('VV', 'HH')):
                found = 20 * np.log10(field[:, k] / SPAN) + 10 * math.log10(4 * math.pi)
                print(f'{name + how:38s} {pol}: ' + ' '.join(f'{v:6.1f}' for v in right[k]) + ' | ' + ' '.join(f'{v:+6.1f}' for v in found - right[k]))
