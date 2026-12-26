"""Random chains of dataset operations on a body of a few points, against a calculation of my own.

After every step: the samples must be those of the body, and what the dataset declares about its body
axes and its range law must be true for them. A declaration that all inputs have must not get lost.

    chains.py [SEED] [SECONDS]
"""
import collections
import sys
import tempfile
import time
import traceback
import warnings
from pathlib import Path

import numpy as np

warnings.simplefilter('ignore')
from GRIM_Backend.datasets.constants import SENTRI_FAR_FIELD_METADATA
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.phase_conventions import plot_phase_conventions
from GRIM_Backend.datasets.transforms import convert_extrusion, crop_dataset, duplicate_dataset, offset_db, translate_phase_center
from GRIM_Backend.io.csv import load_flat_csv, write_flat_csv
from GRIM_Backend.isar.source_frame import BODY_XY_FRAMES, source_frame

C = 299_792_458.
SEED, SECONDS = int(sys.argv[1]) if len(sys.argv) > 1 else 1, float(sys.argv[2]) if len(sys.argv) > 2 else 40.
rng = np.random.default_rng(SEED)
folder = Path(tempfile.mkdtemp())
DRAWING = 'drawing origin (0,0,0), exp(+jwt), monostatic exp(+2jk d.r)'
KINDS = {
    'SENTRi': dict(SENTRI_FAR_FIELD_METADATA),
    'drawing': {'polarization_basis': 'earth V/H', 'phase_reference': DRAWING},
    'in the units': {},                                            # the same text among the units
    'SENTRi with its range law': dict(SENTRI_FAR_FIELD_METADATA, range_phase_convention='S~exp(-j*2*k*R)'),
    'GHOST 2-D': {'complex_field_domain': '2d_layer_potential_bare_integral_amplitude_B', 'time_convention': 'exp(+jwt)'},
    'nothing': {},
    'a law only': {'time_convention': 'exp(+jwt)', 'range_phase_convention': 'exp(-j2kR)'},
    'mirrored law': {'time_convention': 'exp(+jwt)', 'range_phase_convention': 'exp(+j2kR)'},
    'negative time': {'time_convention': 'exp(-jwt)', 'range_phase_convention': 'exp(+j2kR)'},
    'negative time, mirrored': {'time_convention': 'exp(-jwt)', 'range_phase_convention': 'exp(-j2kR)'},
}
VEHICLE = ('SENTRi', 'drawing', 'in the units', 'SENTRi with its range law')
LAW = {'SENTRi with its range law': -1, 'a law only': -1, 'mirrored law': 1, 'negative time': 1, 'negative time, mirrored': -1}
# the sign of the phase +j 2k u.p; with S~exp(sign j2kR) and R = -u.p it is the opposite of the law's
SIGN = {kind: -LAW.get(kind, -1) for kind in KINDS}
TIME = {kind: '-jwt' if 'negative' in kind else '+jwt' for kind in KINDS if kind != 'nothing'}


class Body:
    """What the samples must be."""

    def __init__(self, kind):
        self.kind, self.sign = kind, SIGN[kind]
        self.points = rng.uniform(-.3, .3, (rng.integers(1, 4), 3))
        self.sizes = rng.uniform(.3, 2., len(self.points))
        self.gain = lambda f: 1.
        self.declared, self.law, self.time = kind in VEHICLE or kind == 'GHOST 2-D', LAW.get(kind), TIME.get(kind)
        self.quantity = 'sigma_2d' if kind == 'GHOST 2-D' else 'sigma_3d'
        self.swapped = False

    def field(self, az, el, f):
        """At angles in degrees and frequencies in Hz: [az, el, f]."""
        a, e = np.deg2rad(az)[:, None], np.deg2rad(el)[None]
        look = np.stack(np.broadcast_arrays(np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)))
        path = np.einsum('iae,ni->nae', look, self.points)
        out = np.einsum('n,naef->aef', self.sizes, np.exp(self.sign * 4j * np.pi / C * path[..., None] * f))
        return out * self.gain(f)

    def dataset(self, kind, az, el, f):
        field = self.field(az, el, f)
        kelvin = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz', 'rcs_linear_quantity': self.quantity,
                  'rcs_log_unit': 'dBke' if self.quantity == 'sigma_2d' else 'dBsm'}
        if kind == 'in the units':
            kelvin['phase_reference'] = SENTRI_FAR_FIELD_METADATA['phase_reference']
        return RcsGrid(az, el, f / 1e9, ['VV'], rcs=field[..., None], units=kelvin, extra=dict(KINDS[kind]))


def native(grid):
    degrees = lambda values, unit: np.rad2deg(values) if unit == 'rad' else np.asarray(values, float)
    units = grid.units or {}
    return (degrees(np.asarray(grid.azimuths, float), units.get('azimuth', 'deg')), degrees(np.asarray(grid.elevations, float), units.get('elevation', 'deg')),
            np.asarray(grid.frequencies, float) * {'Hz': 1., 'kHz': 1e3, 'MHz': 1e6, 'GHz': 1e9}[units.get('frequency', 'GHz')])


def turned(points, degrees):
    c, s = np.cos(np.deg2rad(degrees)), np.sin(np.deg2rad(degrees))
    return points @ np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]]).T


def like(body, grid, kind):
    """The same samples in a file of another kind, on the axes of ``grid`` in degrees and GHz."""
    return body.dataset(kind, *native(grid))


def other_kind(body):
    """A kind whose samples follow the same phase law."""
    if body.quantity == 'sigma_2d' or not body.declared or body.time == '-jwt' or body.law == 1 or body.sign < 0:
        return None
    return str(rng.choice([kind for kind in VEHICLE]))


# ---- the operations: each changes the body as the user would expect, and returns the new dataset

def crop(body, grid):
    axis, name = rng.integers(3), None
    values = [grid.azimuths, grid.elevations, grid.frequencies][axis]
    if len(values) < 4:
        return None
    keep = np.sort(rng.choice(len(values), rng.integers(3, len(values)), replace=False))
    return crop_dataset(grid, **{('azimuths', 'elevations', 'frequencies')[axis]: np.asarray(values)[keep]})


def stride(body, grid):
    return crop_dataset(grid, azimuth_stride=2, frequency_stride=int(rng.integers(1, 3))) if len(grid.azimuths) > 8 and len(grid.frequencies) > 5 else None


def offset(body, grid):
    value = float(rng.choice([-30., 3., 17.5, 200., -250., 330.]))
    before = body.gain
    body.gain = lambda f: before(f) * 10. ** (value / 20.)
    return offset_db(grid, value)


def extrusion(body, grid):
    length = float(rng.uniform(.01, 30.))
    before = body.gain
    if body.quantity == 'sigma_3d':
        body.gain, body.quantity = lambda f: before(f) * np.sqrt(C / (2. * length ** 2 * f)), 'sigma_2d'
        return convert_extrusion(grid, to='dbke', length_m=length)
    body.gain, body.quantity = lambda f: before(f) * np.sqrt(2. * length ** 2 * f / C), 'sigma_3d'
    return convert_extrusion(grid, to='dbsm', length_m=length)


def wrap(body, grid):
    return grid.wrap_azimuth(str(rng.choice(['0_360', '-180_180'])))


def shift(body, grid):
    by = float(rng.choice([-90., 90., 7., 180., 360., -13.25]))
    body.points = turned(body.points, by)
    return grid.shift_azimuth(by)


def mirror(body, grid):
    about = float(rng.choice([0., 90., 33.]))
    body.points = turned(turned(body.points, -about) * [1., -1., 1.], about)
    return grid.mirror_about_azimuth(about)


def units(body, grid):
    return grid.convert_axis_units(azimuth=str(rng.choice(['deg', 'rad'])), elevation=str(rng.choice(['deg', 'rad'])), frequency=str(rng.choice(['Hz', 'MHz', 'GHz'])))


def phase_center(body, grid):
    to = rng.uniform(-.2, .2, 3)
    result = translate_phase_center(grid, x_m=to[0], y_m=to[1], z_m=to[2])
    body.points = body.points - to
    body.declared = body.declared or body.law in (None, -1 if body.time != '-jwt' else 1)
    return result


def range_cal(body, grid):
    az, el, f = native(grid)
    slope, away = rng.uniform(.5, 2., len(f)) * np.exp(1j * rng.uniform(-3., 3., len(f))), float(rng.uniform(-.3, .3))
    ramp = np.exp(-4j * np.pi * f * away / C)
    def reference(values):
        extra = {'phase_reference': 'sphere center'} if rng.random() < .5 else {}
        return RcsGrid(grid.azimuths, grid.elevations, grid.frequencies, ['VV'], units=dict(grid.units, rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=extra,
                       rcs=np.broadcast_to(values, grid.shape[:3])[..., None].astype(complex))
    result = grid.range_calibrate(reference(slope * ramp), reference(slope), away)
    body.law, body.time = -1, '+jwt'
    return result


def through_csv(body, grid):
    path = folder / 'table.csv'
    write_flat_csv(grid, path, include_phase=True)
    return load_flat_csv(path, RcsGrid, None)


def through_grim(body, grid):
    return RcsGrid.load(grid.save(str(folder / 'file.grim')))


def copy(body, grid):
    return duplicate_dataset(grid)


def summed(body, grid):
    kind = other_kind(body) or body.kind
    twin = like(body, grid, kind)
    # the units of the axes must agree
    twin = twin.convert_axis_units(**{key: (grid.units or {}).get(key, unit) for key, unit in (('azimuth', 'deg'), ('elevation', 'deg'), ('frequency', 'GHz'))})
    before = body.gain
    law = LAW.get(kind)
    how = rng.integers(3)
    result = grid.coherent_add(twin) if how == 0 else twin.coherent_add(grid) if how == 1 else grid.coherent_subtract(twin.coherent_add(twin))
    body.gain = (lambda f: 2. * before(f)) if how < 2 else (lambda f: -before(f))
    joined(body, kind)
    return result


def joined(body, kind):
    """The declarations after ``kind`` was combined with the body."""
    law = LAW.get(kind)
    body.law = body.law if law == body.law else None
    body.declared = body.declared and (kind in VEHICLE or kind == 'GHOST 2-D')
    if kind == 'nothing':
        body.time = None if body.time is None else body.time


def join(body, grid):
    kind = other_kind(body) or body.kind
    axis = int(rng.choice([0, 2]))
    name = ('azimuths', None, 'frequencies')[axis]
    values = np.asarray([grid.azimuths, None, grid.frequencies][axis])
    if len(values) < 6:
        return None
    at = int(rng.integers(2, len(values) - 2))
    first, second = crop_dataset(grid, **{name: values[:at]}), crop_dataset(grid, **{name: values[at:]})
    twin = like(body, second, kind).convert_axis_units(**{key: (grid.units or {}).get(key, unit) for key, unit in (('azimuth', 'deg'), ('elevation', 'deg'), ('frequency', 'GHz'))})
    parts = [first, twin] if rng.random() < .5 else [twin, first]
    joined(body, kind)
    return RcsGrid.join_many(*parts) if rng.random() < .6 else RcsGrid.stitch_many(*parts, policy=str(rng.choice(['coherent-mean', 'priority-first', 'priority-last'])))


def overlap(body, grid):
    if len(grid.azimuths) < 6:
        return None
    twin = crop_dataset(grid, azimuths=np.asarray(grid.azimuths)[1:-1])
    return RcsGrid.overlap_many(grid, twin)[0]


def align(body, grid):
    if len(grid.azimuths) < 6:
        return None
    return grid.align_to(crop_dataset(grid, azimuths=np.asarray(grid.azimuths)[1:-1]), 'intersect')


def swap(body, grid):
    body.swapped = not body.swapped
    return grid.swap_elevation_azimuth()


STEPS = [crop, stride, offset, extrusion, wrap, shift, mirror, units, phase_center, range_cal, through_csv, through_grim, copy, summed, join, overlap, align, swap]
WHILE_SWAPPED = [crop, offset, units, through_csv, through_grim, copy, swap, swap]
began, tally, wrong, refused, checks = time.monotonic(), collections.Counter(), collections.Counter(), collections.Counter(), 0
while time.monotonic() - began < SECONDS:
    kind = str(rng.choice(list(KINDS)))
    body = Body(kind)
    start, step = float(rng.choice([0., -180., -40., 90.])), float(rng.choice([5., 10., 15.]))
    az = start + step * np.arange(int(rng.choice([360. / step, 360. / step + 1., 12.])))
    el = np.array([0.]) if kind == 'GHOST 2-D' or rng.random() < .5 else np.array([-10., 0., 12.5, 20.])
    f = np.linspace(8e9, 12e9, int(rng.integers(6, 18)))
    grid = body.dataset(kind, az, el, f)
    chain = [kind]
    for _ in range(int(rng.integers(2, 8))):
        step = WHILE_SWAPPED[rng.integers(len(WHILE_SWAPPED))] if body.swapped else STEPS[rng.integers(len(STEPS))]
        keep = (body.points, body.gain, body.declared, body.law, body.time, body.quantity, body.swapped)
        try:
            result = step(body, grid)
        except Exception as error:                                # refused: the body stays as it was
            body.points, body.gain, body.declared, body.law, body.time, body.quantity, body.swapped = keep
            refused[f'{step.__name__}: {type(error).__name__}: {str(error)[:95]}'] += 1
            if not isinstance(error, (ValueError, TypeError)):
                traceback.print_exc()
            continue
        if result is None:
            body.points, body.gain, body.declared, body.law, body.time, body.quantity, body.swapped = keep
            continue
        grid = result
        chain.append(step.__name__)
        tally[step.__name__] += 1
        checks += 1
        a, e, frequencies = native(grid)
        got = np.asarray(grid.rcs)[..., 0]
        want = body.field(e, a, frequencies).transpose(1, 0, 2) if body.swapped else body.field(a, e, frequencies)
        off = np.max(np.abs(got - want)) / np.max(np.abs(want))
        problems = []
        if not off < 2e-4:
            problems.append(f'samples differ by {off:.2g} of the peak')
        frame = source_frame(grid)
        if body.swapped and frame:
            problems.append('declares body axes although elevation and azimuth are swapped')
        # where a frame is declared, the samples follow +j 2k u.p under exp(+jwt)
        if frame in BODY_XY_FRAMES and not body.swapped and body.sign != (1 if (body.time or '+jwt') == '+jwt' else -1):
            problems.append('declares body axes that its samples contradict')
        if body.declared and not body.swapped and not frame and not (body.kind == 'GHOST 2-D' and 'extrusion' in chain):
            problems.append('lost its body axes')
        if frame and not body.declared and not body.swapped and body.kind != 'nothing':
            problems.append(f'declares {frame} that no input has')
        time_sign, law = plot_phase_conventions(grid)
        if law != body.law:
            problems.append(f'range law {law}, right is {body.law}')
        if body.time and time_sign not in (body.time, None) or (body.time and time_sign is None and body.kind not in ('nothing',)):
            problems.append(f'time sign {time_sign}, right is {body.time}')
        for problem in problems:
            wrong[problem.split(' by ')[0] + ' after ' + step.__name__] += 1
            if wrong[problem.split(' by ')[0] + ' after ' + step.__name__] < 4:
                print('WRONG |', ' > '.join(chain), '|', problem, flush=True)
        if problems:
            if len(sys.argv) > 3:
                print('      now:', {key: str(value)[:110] for key, value in {**grid.units, **grid.extra}.items() if 'conv' in key or 'phase' in key or 'domain' in key or 'law' in key or 'unit' in key or key in ('azimuth', 'elevation', 'frequency')}, flush=True)
            break
print(f'seed {SEED}: {checks} steps checked, {sum(wrong.values())} wrong;', ', '.join(f'{name} {count}' for name, count in sorted(tally.items())))
for text, count in wrong.most_common():
    print('   WRONG', count, text)
for text, count in refused.most_common(14):
    print('   refused', count, text)
