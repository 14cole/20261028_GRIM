"""Points and lines that also count on the other side, on vehicles drawn by lot.

    both_sides.py CHECKOUT [HOW MANY [SEED]]

A body that is the same left and right, with a pod that hides some of the features, gets three to six points and two to four lines on its
faces: positions, roll directions, responses without any symmetry, and response settings by lot. The checkbox must add exactly the mirrored
field of the features as placed, so that the whole vehicle looks the same from left and right (VH and HV with the other sign). A second
build, in which some placements are left out, must fit too, and what each part adds ("Results") must sum up to the saved vehicle.
About a second for a vehicle.
"""
import sys
from pathlib import Path

root = Path(sys.argv.pop(1)).resolve()
count = int(sys.argv.pop(1)) if len(sys.argv) > 1 else 25
seed = int(sys.argv.pop(1)) if len(sys.argv) > 1 else 1
sys.path[:0] = [str(root / 'tools/GHOST'), str(root)]
import numpy as np

from ghost_backend.assembly import workflow
from ghost_backend.assembly.inspector import part_cut
from tests import test_assembly_features as shared

FACES = ((2, 1), (2, -1), (0, 1), (0, -1), (1, 1), (1, -1))
wrong = 0


class Vehicle(shared.BuildFiles):
    def runTest(self):
        pass


def drawn(v, rng):
    """Writes a vehicle by lot and returns what to build it with."""
    half = np.array([rng.uniform(.15, .3), rng.uniform(.3, .6), rng.uniform(.08, .15)])
    pod = shared.box((.3 * half[0], .5 * half[1], .1)) + [0., rng.uniform(-.3, .3) * half[1], half[2] + .05]
    shared.write_stl(v.dir / 'box.stl', np.concatenate([shared.box(2 * half), pod]))
    names = ('cavity', 'vent')
    for name in names:
        pattern = shared.handed_point_response(2., 2., rng.uniform(.01, .03), shared.GHZ, height=rng.uniform(.005, .02), first=rng.choice([0., .5]))
        shared.write_point_response(v.dir / f'{name}.grim', pattern)
    angles = np.arange(0., 181., 5.)
    for name in ('seam', 'step'):
        a, b, c, d = rng.normal(size=4) * .02
        turn = np.radians(angles)[:, None]
        shared.write_line_response(v.dir / f'{name}.grim', angles, [shared.GHZ], (a + 1j * b * np.cos(turn)) * np.exp(1j * turn), c * np.sin(turn) + d * np.cos(2 * turn) * 1j)

    def place(face, inside=.9):
        """A place on this face, on either side of the center line but not near it, and clear of the pod."""
        axis, side = face
        while True:
            at = rng.uniform(-inside, inside, 3) * half
            at[axis] = side * half[axis]
            if abs(at[0]) > .35 * half[0]:
                return at
    points, lines = [], []
    for number in range(int(rng.integers(3, 7))):
        axis, side = face = FACES[int(rng.integers(6))]
        normal = np.eye(3)[axis] * side
        points.append([f'p{number}', names[int(rng.integers(2))], *place(face), *normal, *rng.normal(size=3)])
    for number in range(int(rng.integers(2, 5))):
        axis, side = face = FACES[int(rng.integers(6))]
        normal, start = np.eye(3)[axis] * side, place(face)
        path = [start]
        for _ in range(int(rng.integers(1, 4))):
            step = place(face)
            step[0] = abs(step[0]) * np.sign(start[0]) if axis else step[0]         # stays on its side of the center line
            path.append(step)
        for index, (a, b) in enumerate(zip(path, path[1:]), 1):
            lines.append([f'l{number}', ('seam', 'step')[number % 2], index, *a, *b, *normal, *normal])
    shared.write_points(v.dir / 'points.csv', points)
    shared.write_lines(v.dir / 'lines.csv', lines)
    settings = dict(
        point_response_settings={name: dict(one_sided=True) for name in names},         # these responses cover the outer half only
        line_response_settings={name: dict(psi_tm_deg=float(rng.uniform(-90, 90)), psi_te_deg=float(rng.uniform(-90, 90)),
                                           grazing_taper_deg=float(rng.choice([0., 15.])), slant_correction=bool(rng.random() < .5)) for name in ('seam', 'step')})
    return points, lines, settings


def mirrored(field, azimuths):
    return field[(-np.arange(len(azimuths))) % len(azimuths)] * [1., 1., -1.]


def both_on(settings):
    return {kind: {name: {**each, 'mirror': True} for name, each in chosen.items()} for kind, chosen in settings.items()}


v = Vehicle()
v.setUp()
azimuths = np.arange(0., 360., 7.5)
base = v.body('body.grim', azimuths, (-35., -4., 12., 50.))
worst = 0.
for number in range(count):
    rng = np.random.default_rng([seed, number])
    points, lines, settings = drawn(v, rng)
    chosen = dict(point_locations_csv=str(v.dir / 'points.csv'), point_datasets={name: str(v.dir / f'{name}.grim') for name in ('cavity', 'vent')},
                  line_datasets={name: str(v.dir / f'{name}.grim') for name in ('seam', 'step')}, shadow=bool(rng.random() < .8))
    some = dict(enabled_point_placement_ids=tuple(row[0] for row in points[1:]), enabled_line_ids=tuple(sorted({row[0] for row in lines})[1:]))
    said = []
    for part in ({}, some):
        try:
            one = shared.amplitude(v.features(v.plan(base, 'one.grim', **chosen, **settings, **part)))
            plan = v.plan(base, 'both.grim', **chosen, **both_on(settings), **part)
            both = shared.amplitude(v.features(plan))
            saved = shared.load(plan.output_path)
            sums = 0.
            for index, elevation in enumerate(saved['elevations']):
                cut = part_cut(plan, shared.GHZ, float(elevation))
                total = cut['body'] + sum(field for _kind, _name, field in cut['parts'])
                sums = max(sums, np.abs(total - shared.amplitude(saved)[:, index, 0]).max())
        except Exception as error:
            said.append(f'{type(error).__name__}: {str(error)[:200]}')
            continue
        peak = np.abs(one).max()
        off = np.abs(both - one - mirrored(one, azimuths)).max() / peak
        even = np.abs(both - mirrored(both, azimuths)).max() / peak
        sums /= peak
        worst = max(worst, off, even, sums)
        said.append(f'{off:.0e}/{even:.0e}/{sums:.0e}')
        wrong += max(off, even, sums) > 1e-5
    bad = any('Error' in text or float(max(text.split('/'), key=float)) > 1e-5 for text in said)
    wrong += any('Error' in text for text in said)
    if bad or number < 3:
        print(f"{'WRONG' if bad else 'right'} vehicle {number}: {len(points)} points, {len({row[0] for row in lines})} lines, shadow {chosen['shadow']}; "
              f"added less mirrored / left less right / sum of the parts less the saved vehicle, all and some placed: {'  '.join(said)}", flush=True)
v.doCleanups()
print(f'{count} vehicles, largest difference {worst:.1e} of the peak; ' + ('ALL RIGHT' if not wrong else f'{wrong} WRONG'))
sys.exit(bool(wrong))
