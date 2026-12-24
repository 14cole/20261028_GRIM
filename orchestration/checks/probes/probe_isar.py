"""ISAR page: images, composites, masks, image files and comparison, in the backend and in the window.

Point scatterers with known places and sizes supply the truth. Undeclared data follow GRIM's documented
law S = exp(-j 2k (x sin az + y cos az) cos el), with x across and y down range at azimuth 0. Data that
declare the GHOST body frame follow S = exp(+j 2k (X cos az + Y sin az)) and must appear at body X, Y.
"""
from probe_kit import Probe, point_targets
import datetime
import itertools
import os
import re
import numpy as np
from scipy.special import j0

p = Probe('isar')
os.environ['GRIM_FFT_WORKERS'] = '1'    # read once, when the suite is imported
from GRIM_Backend.datasets.constants import SENTRI_FAR_FIELD_METADATA
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar import bpde, masking, mask_geometry, repeats
from GRIM_Backend.isar.artifact import build_isar_manifest
from GRIM_Backend.isar.geometry import image_axis_labels
from GRIM_Backend.scripting import api

C = .299792458    # speed of light in m GHz
UNITS = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz'}
GHOST = {'imaging_coordinate_convention': 'ghost_2d_positive_cos_sin_v1'}
POINTS = [(0, 0, 1), (.3, .2, .8j), (-.2, .35, -.5)]    # x m, y m, amplitude
BODY = [(0, 0, 1), (.6, .1, .8), (-.45, .3, .5 + .2j), (.2, -.55, .6j), (-.3, -.35, -.35), (.75, -.2, .15 - .3j)]
AZ, F = np.linspace(-6, 6, 49), np.linspace(8, 12, 41)
METHODS = ('fast', 'accurate', 'backprojection')


# --- truth ------------------------------------------------------------------
def field(az, f, points=POINTS, el=(0.,)):
    """Exact samples of point scatterers in the undeclared phase law, shaped (az, el, f)."""
    a, e = np.radians(az)[:, None, None], np.radians(el)[None, :, None]
    k = 2 * np.pi * np.asarray(f) / C
    return sum(size * np.exp(-2j * k * (x * np.sin(a) + y * np.cos(a)) * np.cos(e)) for x, y, size in points)


def cosines(n, *parts):
    turn = 2 * np.pi * np.arange(n) / (n - 1)
    return sum(part * np.cos(i * turn) for i, part in enumerate(parts))


TAPERS = {'Hanning': lambda n: cosines(n, .5, -.5),
          'Hamming': lambda n: cosines(n, .54, -.46),
          'Blackman': lambda n: cosines(n, .42, -.5, .08),
          'Blackman-Harris': lambda n: cosines(n, .35875, -.48829, .14128, -.01168),
          'Kaiser β=15': lambda n: np.i0(15 * np.sqrt(np.clip(1 - np.linspace(-1, 1, n) ** 2, 0, 1))) / np.i0(15.),
          'Rectangular': np.ones}


def matched_filter(az, f, samples, x, y, el=0., window='Hanning'):
    """A coherent image by definition: the weighted mean of S exp(+j 2k (x sin az + y cos az) cos el)."""
    k = 4 * np.pi * np.asarray(f) / C * np.cos(np.radians(el))
    seen = np.isfinite(samples)
    weights = np.outer(TAPERS[window](len(az)), TAPERS[window](len(f))) * seen
    image = np.zeros((len(x), len(y)), complex)
    for angle, row in zip(np.radians(az), np.where(seen, samples, 0) * weights):
        image += (np.exp(1j * np.outer(x, k * np.sin(angle))) * row) @ np.exp(1j * np.outer(k * np.cos(angle), y))
    return image / weights.sum()


def rings(f, points, x, y):
    """A full-circle image in closed form: each scatterer draws J0(2k r), averaged over the Hann window."""
    weights = TAPERS['Hanning'](len(f))
    distance = [np.hypot(x[:, None] - px, y[None, :] - py) for px, py, _size in points]
    return sum(w * size * j0(4 * np.pi * v / C * r) for w, v in zip(weights, f)
               for r, (_x, _y, size) in zip(distance, points)) / weights.sum()


# --- the suite's backend ----------------------------------------------------
def grid(az, f, samples, el=(0.,), pols=('VV',), extra=(), units=UNITS):
    return RcsGrid(az, el, f, list(pols), rcs=np.reshape(samples, (len(az), len(el), len(f), len(pols))),
                   units=dict(units), extra=dict(extra))


def form(data, **options):
    """Images of a selection, through the scripting entry point."""
    return api.form_isar(data, retain_complex=True, **{'aperture_mode': 'coherent', **options})[0]


def attempt(call):
    """The images a request gives, and its outcome in words: the looks of each image, or why it was refused."""
    try:
        result = call()
    except ValueError as error:
        return [], f'refused: {error}'
    if not isinstance(result, list):
        return [], 'accepted'
    return result, '; '.join(f"{band['az_values'][0]:g} to {band['az_values'][-1]:g}" for band in result)


def outcome(call):
    return attempt(call)[1]


def numbers(part, *keys):
    return [np.nan if part.get(key) is None else part[key] for key in keys]


def record(name, band):
    """Pixels (thinned), axes and quality numbers of one image."""
    level = np.asarray(band['magnitude'])
    step = -(-max(level.shape) // 160)
    p.value(f'{name}: pixels', level[::step, ::step])
    p.value(f'{name}: strongest pixel of each column and row',
            np.r_[np.fmax.reduce(level, axis=1), np.fmax.reduce(level, axis=0)])
    p.value(f'{name}: axes', np.r_[band['x_range'], band['y_range']])
    if band.get('composite'):
        centers = [look['center_degrees'] for look in band['composite_sublooks']]
        p.value(f'{name}: number of looks, first center, spacing deg',
                [len(centers), centers[0], centers[1] - centers[0]])
        return
    cuts = [band['psf']['cross_range'], band['psf']['range']]
    p.value(f'{name}: resolution, half extents, -3 dB widths', numbers(
        band['sampling'], 'cross_resolution', 'range_resolution', 'cross_half_extent', 'range_half_extent')
        + [numbers(cut, 'power_fwhm')[0] for cut in cuts])
    p.value(f'{name}: sidelobes dB', [v for cut in cuts for v in numbers(cut, 'pslr_db', 'islr_db')])
    p.value(f'{name}: coverage and gaps', numbers(
        band, 'phase_coverage', 'az_nonuniformity', 'az_gap_count', 'az_gap_fraction', 'az_largest_gap',
        'freq_nonuniformity', 'freq_gap_count', 'freq_gap_fraction') + [numbers(band, 'freq_largest_gap')[0] / 1e9])


def locate(name, band, targets, within_db=.4, within_m=0.):
    """Every target must be a peak at its level, within a pixel (or within_m if wider) of its place."""
    scale = band['image_contract']['distance_scale_per_metre']
    x, y, level = band['x_range'] / scale, band['y_range'] / scale, np.nan_to_num(band['magnitude'])
    found = []
    for tx, ty, size in targets:
        i, j = np.flatnonzero(abs(x - tx) < .09), np.flatnonzero(abs(y - ty) < .06)
        near = level[np.ix_(i, j)]
        best = np.unravel_index(near.argmax(), near.shape)
        found.append((x[i[best[0]]] - tx, y[j[best[1]]] - ty, 20 * np.log10(near[best] / abs(size))))
    found = np.array(found)
    p.value(f'{name}: target errors (x m, y m, dB)', found)
    worst = abs(found).max(axis=0)
    p.check(f'{name}: targets at their places and levels',
            worst[0] <= max(within_m, 1.01 * abs(x[1] - x[0])) and worst[1] <= max(within_m, 1.01 * abs(y[1] - y[0]))
            and worst[2] <= within_db,
            f'largest errors {worst[0]:.4f} m, {worst[1]:.4f} m, {worst[2]:.2f} dB')


def gap(band, truth, targets=None):
    """Largest difference of the complex pixels from truth(x, y), everywhere or only at the targets."""
    scale = band['image_contract']['distance_scale_per_metre']
    x, y = band['x_range'] / scale, band['y_range'] / scale
    image = api.physical_coefficients(band['complex_image'], band['x_range'], band['y_range'], band['image_contract'])
    if targets is None:
        return abs(image - truth(x, y)).max()
    i, j = zip(*[(abs(x - tx).argmin(), abs(y - ty).argmin()) for tx, ty, _size in targets])
    return abs(image[i, j] - np.diag(truth(x[list(i)], y[list(j)]))).max()


def coherent(name, band, truth, limit, targets=None):
    error = gap(band, truth, targets)
    p.check(f'{name}: complex pixels match the exact sum', error < limit, f'largest error {error:.2g}')


samples = field(AZ, F)[:, 0]
sector = grid(AZ, F, samples)
with p.step('reconstructions'):
    exact = lambda x, y: matched_filter(AZ, F, samples, x, y)
    for method in (*METHODS, 'auto'):
        band, = form(sector, reconstruction=method)
        record(method, band)
        locate(method, band, POINTS)
        p.text(f'{method}: method used and labels',
               ' | '.join([band['resolved_reconstruction'], *image_axis_labels(band, 'm')]))
        if method == 'backprojection':
            coherent(method, band, exact, 2e-5)
        else:
            coherent(method, band, exact, .1, POINTS)

with p.step('windows and zero padding'):
    lone = grid(AZ, F, field(AZ, F, [(0, 0, 1)]))
    for window, taper in TAPERS.items():
        # A lone point at the origin has the same sample everywhere, so its cuts are the window transforms.
        band, = form(lone, reconstruction='accurate', window=window)
        size = band['magnitude'].shape
        cuts = band['magnitude'][:, size[1] // 2], band['magnitude'][size[0] // 2]
        worst = max(abs(cut - abs(np.fft.fftshift(np.fft.fft(taper(n), len(cut)))) / taper(n).sum()).max()
                    for cut, n in zip(cuts, (len(AZ), len(F))))
        p.value(f'{window}: cuts through a lone point', np.r_[cuts])
        p.value(f'{window}: sidelobes dB and -3 dB widths', [
            numbers(band['psf'][axis], 'pslr_db', 'islr_db', 'power_fwhm') for axis in ('cross_range', 'range')])
        p.check(f'{window}: cuts are the window transform', worst < 1e-4, f'largest error {worst:.2g}')
        band, = form(sector, reconstruction='backprojection', window=window)
        coherent(f'backprojection, {window}', band,
                 lambda x, y: matched_filter(AZ, F, samples, x, y, window=window), 2e-5)
    p.text('unknown window', outcome(lambda: form(sector, window='Triangle')))

with p.step('axes and units'):
    az, f = np.linspace(-4, 4, 81), np.linspace(9, 11, 70)
    fine = grid(az, f, field(az, f, el=(25.,)), el=(25.,))
    metres, = form(fine, reconstruction='fast')
    record('81 looks at elevation 25', metres)
    locate('81 looks at elevation 25', metres, POINTS)
    shrink = np.cos(np.radians(25))
    n_x, n_y = metres['magnitude'].shape
    p.check('padding is at least four times', n_x >= 4 * 81 and n_y >= 4 * 70, f'{n_x} by {n_y} pixels')
    # The unambiguous width of a uniform sweep is c / (2 step), stretched by the elevation projection.
    wide = [C / (2 * 10 * np.radians(.1) * shrink), C / (2 * (f[1] - f[0]) * shrink)]
    axes = [w * (np.arange(n) - n // 2) / n for w, n in zip(wide, (n_x, n_y))]
    p.check('axes follow c/2 over the sampling step', np.allclose(metres['x_range'], axes[0], rtol=1e-6)
            and np.allclose(metres['y_range'], axes[1], rtol=1e-6), f"{metres['x_range'][-1]} {axes[0][-1]}")
    p.check('resolution is c/2 over the bandwidth and the arc', np.allclose(
        numbers(metres['sampling'], 'cross_resolution', 'range_resolution'),
        [C / (2 * 10 * np.radians(8) * shrink), C / (2 * 2 * shrink)], rtol=1e-6), metres['sampling'])
    for unit, metre in (('in', 1 / .0254), ('ft', 1 / .3048)):
        band, = form(fine, reconstruction='fast', length_unit=unit)
        p.value(f'axes in {unit}', np.r_[band['x_range'], band['y_range']])
        p.check(f'{unit} only rescales the axes', np.allclose(band['x_range'], metres['x_range'] * metre, rtol=1e-9)
                and np.allclose(band['y_range'], metres['y_range'] * metre, rtol=1e-9)
                and np.array_equal(band['magnitude'], metres['magnitude']))
    band, = form(grid(np.radians(az), f * 1e3, fine.rcs, el=np.radians([25]), units={
        'azimuth': 'rad', 'elevation': 'rad', 'frequency': 'MHz'}), reconstruction='fast')
    p.check('radians and MHz give the image of degrees and GHz',
            np.allclose(band['x_range'], metres['x_range'], rtol=1e-9)
            and np.allclose(band['magnitude'], metres['magnitude'], atol=1e-6))

with p.step('scene limits and flips'):
    for method in METHODS:
        scene, = form(sector, reconstruction=method, scene_half_extent_m=(.45, .4))
        record(f'{method} within .45 by .4 m', scene)
        locate(f'{method} within .45 by .4 m', scene, POINTS)
        edge = [abs(scene[axis]).max() for axis in ('x_range', 'y_range')]
        p.check(f'{method} respects the scene limits',
                .4 < edge[0] <= .45 + 1e-9 and .38 < edge[1] <= .4 + 1e-9, edge)
        mirrored, = form(sector, reconstruction=method, flip_x=True, flip_y=True)
        locate(f'{method} flipped', mirrored, [(-x, -y, size) for x, y, size in POINTS])
    fast, = form(sector, reconstruction='fast')
    inside = np.ix_(abs(fast['x_range']) <= .45, abs(fast['y_range']) <= .4)
    cropped, = form(sector, reconstruction='fast', scene_half_extent_m=(.45, .4))
    p.check('cropping keeps the pixels', np.array_equal(cropped['magnitude'], fast['magnitude'][inside]))
    looks = np.arange(-5, 5.01, .2)
    resampled, = form(sector, reconstruction='fast', azimuth_target_degrees=looks)
    record('fast on a requested azimuth grid', resampled)
    locate('fast on a requested azimuth grid', resampled, POINTS)

with p.step('sweeps through 0/360'):
    turn = np.arange(0, 360, .25)
    turns = {'sweep 0 to 359.75': turn, 'sweep that stores 0 and 360': np.append(turn, 360)}
    centers = {'centered on 0': {'aperture_center_degrees': 0.}, 'without a center': {}}
    for method in METHODS:
        plain = form(sector, reconstruction=method)[0]['complex_image']
        for (name, az), (center, options) in itertools.product(turns.items(), centers.items()):
            near = np.flatnonzero((az <= 6) | (az >= 354))
            bands, told = attempt(lambda: form(
                grid(az, F, field(az, F)), reconstruction=method, azimuth_indices=near, **options))
            case = f'{method}, looks 354 to 6 of a {name}, {center}'
            p.text(case, told)
            if len(bands) == 1:         # neither refused nor drawn as two images
                image = bands[0]['complex_image']
                p.check(f'{case}: the image of looks -6 to 6',
                        image.shape == plain.shape and abs(image - plain).max() < 1e-6)
    apart = np.r_[20:40, 60:80]
    p.text('two sectors with a gap', outcome(lambda: form(grid(turn, F, field(turn, F)), azimuth_indices=apart)))

with p.step('uneven and missing samples'):
    uneven = 8 + 4 * np.linspace(0, 1, 41) ** 1.15
    looks, tones = np.r_[0:20, 27:49], np.r_[0:12, 20:41]
    blank = samples.copy()
    blank[20:27] = np.nan
    cases = {'uneven frequencies': (AZ, uneven, field(AZ, uneven)[:, 0]), 'blank looks': (AZ, F, blank),
             'missing looks': (AZ[looks], F, samples[looks]), 'missing band': (AZ, F[tones], samples[:, tones])}
    for case, (az, f, data) in cases.items():
        for method in METHODS:
            band, = form(grid(az, f, data), reconstruction=method, scene_half_extent_m=(.45, .4),
                         aperture_center_degrees=0.)
            record(f'{case}, {method}', band)
            p.text(f'{case}, {method}: quality notes', ' | '.join(band['accuracy_plan']['warnings']))
            truth = lambda x, y: matched_filter(az, f, data, x, y)
            if method == 'backprojection':
                coherent(f'{case}, {method}', band, truth, 1e-4)
            else:
                coherent(f'{case}, {method}', band, truth, .12, POINTS)

with p.step('conventions and metadata'):
    turned = [(-x, -y, size) for x, y, size in POINTS]
    for name, extra, places in (('exp(-jwt)', {'time_convention': 'exp(-jwt)'}, POINTS),
                                ('exp(+j2kR)', {'range_phase_convention': 'exp(+j2kR)'}, turned)):
        band, = form(grid(AZ, F, samples.conj(), extra=extra), reconstruction='accurate')
        locate(f'conjugate data declared {name}', band, places)
        p.text(f'conjugate data declared {name}: notes', ' | '.join(band['isar_metadata_notes']))
    unsuited = {'acquisition_geometry': 'bistatic near field', 'phase_center_motion': 'drifting'}
    band, = form(grid(AZ, F, samples, extra=unsuited))
    p.text('bistatic near-field data with a drifting center: notes', ' | '.join(band['isar_metadata_notes']))

with p.step('refused inputs'):
    power = RcsGrid(AZ, [0.], F, ['VV'], rcs_power=abs(samples[:, None, :, None]) ** 2, units=dict(UNITS))
    plain_units = {'azimuth': 'deg', 'elevation': 'deg'}
    for case, call in {
            'power only': lambda: form(power),
            'no frequency unit': lambda: form(grid(AZ, F, samples, units=plain_units)),
            'one look': lambda: form(grid(AZ[:1], F, samples[:1])),
            'one frequency': lambda: form(grid(AZ, F[:1], samples[:, :1])),
            'a lone look apart from the others': lambda: form(grid(np.r_[AZ, 90], F, np.r_[samples, samples[:1]])),
            'straight up': lambda: form(grid(AZ, F, samples, el=(90.,))),
            'no finite sample': lambda: form(grid(AZ, F, samples * np.nan)),
            'unknown reconstruction': lambda: form(sector, reconstruction='guess')}.items():
        p.text(f'{case} is refused', outcome(call))

with p.step('full circle and body frames'):
    f, turn = np.linspace(1.5, 3, 16), np.arange(0, 360, 1.5)
    body = point_targets(turn, [0.], f, ('VV',))
    swapped = [(-y, -x, size) for x, y, size in BODY]     # where the undeclared law draws a GHOST body
    for name, extra, half, places in (('undeclared data', {}, .85, '-Y, -X'), ('GHOST data', GHOST, .4, 'X, Y'),
                                      ('SENTRi data', SENTRI_FAR_FIELD_METADATA, .4, None)):
        band, = form(grid(turn, f, body, extra=extra), scene_half_extent_m=(half, half))
        record(f'full circle, {name}', band)
        p.text(f'full circle, {name}: labels and notes', ' | '.join(
            [band['resolved_reconstruction'], *image_axis_labels(band, 'm'), *band['isar_metadata_notes']]))
        misses = {frame: gap(band, lambda x, y: rings(f, spots, x, y))
                  for frame, spots in (('X, Y', BODY), ('-Y, -X', swapped))}
        p.text(f'full circle, {name}: a body point X, Y appears at', min(misses, key=misses.get))
        if places:
            p.check(f'full circle, {name}: complex pixels match the exact rings', misses[places] < 1e-3, misses)
    closed = np.append(turn, 360)       # the first look twice must not count twice
    band, = form(grid(closed, f, point_targets(closed, [0.], f, ('VV',)), extra=GHOST), scene_half_extent_m=(.3, .3))
    coherent('full circle that stores 0 and 360', band, lambda x, y: rings(f, BODY, x, y), 1e-3)
    for center in (0., 30., 250.):
        az = center + AZ
        for name, extra, data, turned in (
                ('undeclared data', {}, field(az, F), center),
                # In the GHOST law a body point (X, Y) has the phase of an undeclared point (-Y, -X).
                ('GHOST data', GHOST, field(az, F, [(-y, -x, size) for x, y, size in POINTS]), 270 - center)):
            c, s = np.cos(np.radians(turned)), np.sin(np.radians(turned))
            band, = form(grid(az, F, data, extra=extra), reconstruction='accurate')
            contract, title = band['image_contract'], f'{name} seen from {center:g} deg'
            locate(title, band, [(x * c - y * s, x * s + y * c, size) for x, y, size in POINTS])
            p.check(f'{title}: axes point across and down range', np.allclose(
                [contract['cross_range_basis'], contract['range_basis']], [[c, -s, 0], [s, c, 0]], atol=1e-9))
            p.text(f'{title}: labels', ' | '.join(image_axis_labels(band, 'm', explicit_frame=True)))

with p.step('composite'):
    # Points far enough apart, and samples close enough together, that no look folds one point onto another.
    f, turn = np.linspace(4.5, 5.5, 13), np.arange(0, 360, .5)
    places = [(0, 0, 1), (.6, .1, .8), (-.45, .3, .5), (.2, -.55, .6)]
    swapped = [(-y, -x, size) for x, y, size in places]
    whole = dict(aperture_mode='composite', scene_half_extent_m=(.7, .7), composite_side=256)
    for name, (extra, shown) in {'undeclared data': ({}, swapped), 'GHOST data': (GHOST, places),
                                 'SENTRi data': (SENTRI_FAR_FIELD_METADATA, None)}.items():
        band, = form(grid(turn, f, field(turn, f, swapped), extra=extra), **whole)
        record(f'composite, {name}', band)
        p.text(f'composite, {name}: labels and notes', ' | '.join(
            [*image_axis_labels(band, 'm'), *band['accuracy_plan']['warnings']]))
        if shown:
            locate(f'composite, {name}', band, shown, within_m=.015)    # a tenth of the resolution of one look
        if extra is GHOST:
            band, = form(grid(turn, f, field(turn, f, swapped), extra=extra), flip_x=True, flip_y=True, **whole)
            locate('composite, mirrored both ways', band, [(-x, -y, size) for x, y, size in shown], within_m=.015)
    # A point that flashes over 3 degrees. Its level should not depend on where the looks happen to be cut.
    az, levels = np.arange(-30, 30.1, .25), []
    for center in np.arange(-5, 5.1, 1.25):
        flash = np.exp(-4 * np.log(2) * ((az - center) / 3) ** 2)[:, None, None] * field(az, f, [(0, 0, 1)])
        band, = form(grid(az, f, flash), aperture_mode='composite', scene_half_extent_m=(.2, .2), composite_side=64)
        levels.append(20 * np.log10(band['magnitude'].max()))
    p.value('composite: level dB of a 3 deg flash at -5 to 5 deg', levels)


def recipe(data, f, **more):
    """The settings that a formed image carries along, as the window keeps them."""
    return {'dataset': data, 'bands': [list(range(len(data.azimuths)))], 'freq_indices_sorted': list(range(len(f))),
            'freq_hz': np.asarray(f) * 1e9, 'elev_idx': 0, 'pol_idx': 0, 'elevation_deg': data.elevations[0],
            'window_name': 'Hanning', 'recon': 'accurate', 'unit_name': 'm', 'flip_x': False, 'flip_y': False, **more}


def misfit(found, truth):
    return np.linalg.norm(found - truth) / np.linalg.norm(truth)


def box(x, y, half_x, half_y):
    return [(x - half_x, y - half_y), (x + half_x, y - half_y), (x + half_x, y + half_y), (x - half_x, y + half_y)]


CUT_AZ, CUT_F = np.linspace(-5, 5, 21), np.linspace(9, 11, 21)
THREE = [(0, -.3, 1), (.3, .2, .8j), (-.35, .15, -.5)]     # the second one is cut out
CUT = box(.3, .2, .16, .14)
CUT_DATA = field(CUT_AZ, CUT_F, THREE, el=(25.,))[..., None]
scene = grid(CUT_AZ, CUT_F, CUT_DATA, el=(25.,))
with p.step('mask cuts'):
    alone = field(CUT_AZ, CUT_F, THREE[1:2], el=(25.,))[..., None]
    for method in METHODS:
        band, = form(scene, reconstruction=method)
        image = masking.image_from_band(band, recipe(scene, CUT_F))
        (kept, inside), (rest, outside) = masking.comparison_cuts(image, CUT, name='cut')
        p.value(f'{method}: samples of the include cut', inside.rcs)
        p.value(f'{method}: samples of the exclude cut', outside.rcs)
        p.value(f'{method}: peak dB of the plotted, include and exclude images',
                20 * np.log10([np.nanmax(item.magnitude) for item in (image, kept, rest)]))
        p.check(f'{method}: include plus exclude give back the data',
                abs(inside.rcs + outside.rcs - CUT_DATA).max() < 1e-12)
        both = np.nan_to_num(kept.complex_image) + np.nan_to_num(rest.complex_image)
        p.value(f'{method}: include plus exclude image against the plotted image, largest difference',
                abs(both - image.complex_image).max())
        errors = misfit(inside.rcs, alone), misfit(outside.rcs, CUT_DATA - alone)
        p.value(f'{method}: misfit to the separate targets', errors)
        p.check(f'{method}: the cut separates the target', errors[0] < .3 and errors[1] < .3, errors)
        everything = masking.finish_cut(image, box(0, 0, 9, 9), include=True, name='all')[1]
        p.check(f'{method}: a mask around everything returns the data', np.array_equal(everything.rcs, CUT_DATA))
        path = p.work / f'{method}.grim-image.npz'
        masking.save_image(path, image)
        back = masking.load_image(path)
        same = [np.array_equal(getattr(back, part), getattr(image, part))
                for part in ('x', 'y', 'magnitude', 'complex_image')]
        again = masking.finish_cut(back, CUT, include=True, name='cut')[1]
        p.check(f'{method}: a reopened image is the same and cuts the same',
                all(same) and np.array_equal(again.rcs, inside.rcs), same)
    holes = CUT_DATA.copy()
    holes[4:7] = np.nan
    gaps = grid(CUT_AZ, CUT_F, holes, el=(25.,))
    band, = form(gaps, reconstruction='accurate')
    image = masking.image_from_band(band, recipe(gaps, CUT_F))
    (_, inside), (_, outside) = masking.comparison_cuts(image, CUT, name='cut')
    total = inside.rcs + outside.rcs
    p.value('include cut of data with blank looks', inside.rcs)
    p.check('blank looks stay blank in both cuts, the others add up',
            np.array_equal(np.isnan(inside.rcs), np.isnan(holes))
            and np.array_equal(np.isnan(total), np.isnan(holes)) and np.nanmax(abs(total - holes)) < 1e-12)
    band, = form(scene, reconstruction='accurate', scene_half_extent_m=(.2, .2))
    small = masking.image_from_band(band, recipe(scene, CUT_F))
    p.text('a cut from an image that leaves targets out', outcome(
        lambda: masking.finish_cut(small, box(0, 0, .1, .1), include=True, name='cut')))
    turn = np.arange(0, 360, .5)
    near = np.flatnonzero((turn <= 5) | (turn >= 355))
    full = grid(turn, CUT_F, field(turn, CUT_F, THREE))
    band, = form(full, reconstruction='accurate', azimuth_indices=near, aperture_center_degrees=0.)
    image = masking.image_from_band(band, recipe(full, CUT_F))
    inside = masking.finish_cut(image, CUT, include=True, name='cut')[1]
    p.value('azimuths of a cut through 0/360', inside.azimuths)
    p.check('a cut through 0/360 keeps its samples with their azimuths',
            misfit(inside.rcs, field(inside.azimuths, CUT_F, THREE[1:2])[..., None]) < .3)
    band, = form(full, aperture_mode='composite', scene_half_extent_m=(.5, .5), composite_side=64)
    image = masking.image_from_band(band, recipe(full, CUT_F, aperture_mode='composite'))
    cuts = [masking.cut_image(image, CUT, include=include, name='cut') for include in (True, False)]
    p.check('composite image cuts add up to the image', np.array_equal(
        np.fmax(cuts[0].magnitude, cuts[1].magnitude), image.magnitude))
    p.text('radar cut from a composite', outcome(lambda: masking.finish_cut(image, CUT, include=True, name='cut')))

with p.step('reusable masks'):
    # A mask drawn at azimuth 0 in metres, used on images in inches of the same body seen from 30 degrees.
    band, = form(scene, reconstruction='accurate')
    drawn = masking.image_from_band(band, recipe(scene, CUT_F))
    file = p.work / 'corner.csv'
    mask_geometry.save_mask(file, drawn, CUT, include=False)
    az = 30 + CUT_AZ
    other = grid(az, CUT_F, field(az, CUT_F, THREE))
    for name, flips in (('30 deg to the side', {}), ('30 deg to the side and mirrored', {'flip_x': True})):
        band, = form(other, reconstruction='accurate', length_unit='in', **flips)
        image = masking.image_from_band(band, recipe(other, CUT_F, unit_name='in', **flips))
        vertices, definition = mask_geometry.load_mask(file, image)
        p.value(f'mask reused in inches {name}', vertices)
        if not flips:
            c, s = np.cos(np.radians(30)), np.sin(np.radians(30))
            expected = np.array([(x * c - y * s, x * s + y * c) for x, y in CUT]) / .0254
            p.check('a reused mask stays on the body', np.allclose(vertices, expected, atol=1e-6),
                    f'{vertices[0]} {expected[0]}')
    p.text('a reused mask keeps its operation', definition['operation'])
    ghost = grid(CUT_AZ, CUT_F, field(CUT_AZ, CUT_F, THREE), extra=GHOST)
    band, = form(ghost, reconstruction='accurate')
    facing = masking.image_from_band(band, recipe(ghost, CUT_F))
    p.text('a mask from undeclared data used on a GHOST body frame',
           outcome(lambda: mask_geometry.load_mask(file, facing)))
    file.write_text(file.read_text(encoding='utf-8').replace('0.1', '0.2', 1), encoding='utf-8')
    p.text('a mask file that was edited by hand', outcome(lambda: mask_geometry.load_mask(file, drawn)))

with p.step('image files, recipes and comparison'):
    def saved(name, data, **options):
        """An image with its manifest, written to disk and read back."""
        bands = form(data, reconstruction='accurate', scene_half_extent_m=(.45, .4), **options)
        manifest = build_isar_manifest(data, recipe(data, F, window_name=options.get('window', 'Hanning')), bands, 0.)
        path = p.work / f'{name}.isar.npz'
        api.save_isar_artifact(path, bands, manifest)
        again, (stored,) = api.load_isar_artifact(path)
        parts = ('x_range', 'y_range', 'complex_image')
        p.check(f'{name}: the image file is an exact copy', all(np.array_equal(stored[k], bands[0][k]) for k in parts)
                and all(again[k] == manifest[k] for k in ('source', 'formation')))
        return again, api.hydrate_band(stored, again)
    first = saved('first', sector)
    second = saved('3 dB weaker', grid(AZ, F, samples * 10 ** (-3 / 20)))
    result = api.compare_images(*first, *second)
    loud = result['a_db'] > -60
    p.value('first minus weaker image dB, smallest and largest where the first is above -60 dB',
            [result['delta_db'][loud].min(), result['delta_db'][loud].max()])
    p.value('first minus weaker image, statistics', list(result['statistics'].values()))
    p.check('the weaker image is 3 dB lower', abs(result['delta_db'][loud] - 3).max() < 1e-3)
    third = saved('other window', sector, window='Rectangular')
    p.text('comparing images with different windows', outcome(lambda: api.compare_images(*first, *third)))
    facing = saved('GHOST frame', grid(AZ, F, samples, extra=GHOST))
    p.text('comparing an undeclared image with a GHOST image', outcome(lambda: api.compare_images(*first, *facing)))
    settings = api.recipe_from_params(recipe(sector, F, scene_half_extent_m=(.45, .4)))
    api.save_recipe(p.work / 'image.json', settings)
    settings = api.load_recipe(p.work / 'image.json')
    band, = form(sector, **api.recipe_arguments(sector, settings))
    p.check('a saved recipe forms the same image', np.array_equal(band['complex_image'], first[1]['complex_image']))

with p.step('paired samples, sparse fits and repeated sweeps'):
    draw = np.random.default_rng(5)
    az, f, pairs = draw.uniform(-20, 20, 60), draw.uniform(8, 12, 60), np.arange(60)
    exact = field(az, f, el=(25.,))[pairs, 0, pairs]
    places, sizes = np.array([(x, y) for x, y, _size in POINTS]), np.array([size for _x, _y, size in POINTS])
    operator = api.PolarPointOperator(np.radians(az), f * 1e9, places, elevation_degrees=25.)
    p.check('scattered samples follow the exact field', abs(operator.forward(sizes) - exact).max() < 1e-10)
    noise = draw.normal(size=60) + 1j * draw.normal(size=60)
    back = operator.adjoint(noise)
    p.value('scattered samples: adjoint', back)
    p.check('forward and adjoint agree', abs(np.vdot(noise, exact) - np.vdot(back, sizes)) < 1e-9)

    lattice = np.array([(x, y) for x in np.arange(-.4, .41, .2) for y in np.arange(-.3, .31, .2)])
    truth = np.zeros(len(lattice), complex)
    truth[[3, 11, 17]] = 1, .6j, -.4
    points = [(*place, size) for place, size in zip(lattice, truth)]
    data = field(CUT_AZ, CUT_F, points).ravel()
    solved = bpde.solve_bpdn_components(data, [bpde.PointScattererDictionary(
        'body', np.radians(CUT_AZ), CUT_F * 1e9, lattice)], sigma=1e-3 * np.linalg.norm(data))
    p.value('sparse fit: sizes on the lattice', solved.coefficients['body'])
    p.check('a sparse fit finds the points', solved.converged and abs(solved.coefficients['body'] - truth).max() < .01)

    drift = [1, .9 * np.exp(.4j), 1.1 * np.exp(-.7j), np.exp(1.1j), .95]
    start = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)
    sweeps = []
    for i, factor in enumerate(drift):
        data = factor * samples + 1e-3 * (draw.normal(size=samples.shape) + 1j * draw.normal(size=samples.shape))
        if i == 2:
            data[10:13] += .5       # something passed through the range during the third sweep
        sweeps.append(repeats.IsarSweep(f'sweep {i}', start + datetime.timedelta(minutes=i), grid(AZ, F, data)))
    steady = np.ones(samples.shape, bool)
    steady[8:15] = False            # the looks that the user does not trust for the drift
    screen = repeats.RepeatAcquisitionStack(sweeps).screen_transients(
        elevation_index=0, polarization_index=0, registration_guard=steady)
    found = [item.multiplier_to_reference for item in screen.registrations]
    p.value('repeated sweeps: factors back to the first', found)
    p.value('repeated sweeps: flagged samples', screen.candidate_outlier_mask)
    flags = screen.candidate_outlier_mask.copy()
    passing, flags[2, 10:13] = flags[2, 10:13].mean(), False
    p.check('repeated sweeps: drift removed and the passer-by flagged',
            abs(np.array(found) * drift - 1).max() < 1e-3 and passing > .9 and flags.mean() < .03,
            (found, passing, flags.mean()))


# --- the main window ---------------------------------------------------------
def ready():
    """No image is being formed or waiting to be."""
    return not getattr(window, '_isar_busy', False) and getattr(window, '_isar_pending', None) is None


def press(control):
    control.click()
    p.pump(ready, what='the image')


def load(name, data):
    """Drop a dataset file on the window."""
    path, rows = p.work / f'{name}.grim', window.table.rowCount()
    data.save(str(path))
    window._handle_files_dropped([str(path)])
    p.pump(lambda: window.table.rowCount() > rows, what=f'{name} in the table')
    return rows


def pick(row, pols=(0,), elevations=(0,)):
    """Select a dataset, every frequency and azimuth, and the given polarizations and elevations."""
    window.table.selectRow(row)
    p.pump()
    window.list_freq.selectAll()
    window.list_az.selectAll()
    for listing, wanted in ((window.list_pol, pols), (window.list_elev, elevations)):
        for i in range(listing.count()):
            listing.item(i).setSelected(i in wanted)
    p.pump()


def choose(combo, text):
    """Pick the entry of a drop-down list that starts with a text."""
    combo.setCurrentIndex(next(i for i in range(combo.count()) if combo.itemText(i).startswith(text)))


def enter(check, *pairs):
    """Fill in number boxes, then switch their option on."""
    for spin, value in pairs:
        spin.setValue(value)
    check.setChecked(True)


def canvas_images():
    """What the canvas holds: x, y in metres and levels[x, y] of each image."""
    metre = {'m': 1, 'in': .0254, 'ft': .3048}
    images = []
    for mesh in window._isar_meshes:
        held = mesh._grim_image_record
        images.append((held.x * metre[held.x_unit], held.y * metre[held.y_unit], np.asarray(mesh.native_values).T))
    return images


def on_canvas(name, targets, within_db=.4, within_m=0.):
    """Record the image on the canvas, in dB down to -60, and find the targets on it."""
    (x, y, level), = canvas_images()
    step = -(-max(level.shape) // 160)
    p.value(f'window, {name}: pixels', np.maximum(level[::step, ::step], -60))
    held = window._isar_meshes[0]._grim_image_record
    p.value(f'window, {name}: axes', np.r_[held.x, held.y])
    locate(f'window, {name}', {'x_range': x, 'y_range': y, 'magnitude': 10 ** (level / 20),
                               'image_contract': {'distance_scale_per_metre': 1.}}, targets, within_db, within_m)


def status():
    """The message under the plot without the elapsed time."""
    return re.sub(r'in [0-9.]+ ?s\b', 'in ... s', window.status.currentMessage())


def captions(name):
    """Record the titles and the labels of the axes and of the color scale."""
    axes = [mesh.axes for mesh in window._isar_meshes]
    p.text(f'window, {name}: captions', ' | '.join([
        *(ax.get_title() for ax in axes), axes[0].get_xlabel(), axes[0].get_ylabel(),
        window.plot_colorbars[0].ax.get_ylabel()]))


def mouse(ax, *points):
    """Move to a point of a plot, press, drag along the others and release."""
    canvas = ax.figure.canvas
    canvas.draw()
    spots = [ax.transData.transform(point) for point in points]
    for kind, (x, y) in [('motion_notify_event', spots[0]), ('button_press_event', spots[0]),
                         *(('motion_notify_event', spot) for spot in spots[1:]), ('button_release_event', spots[-1])]:
        canvas.callbacks.process(kind, MouseEvent(kind, canvas, x, y, button=1))
    p.pump()


with p.step('window: ISAR'):
    from matplotlib.backend_bases import MouseEvent
    from GRIM_Backend.ui.image_measurement import ImageMeasurement
    window = p.window()
    co = field(AZ, F, el=(0., 25.))
    first = load('three points', grid(AZ, F, np.stack([co, .5 * co], -1), el=(0., 25.), pols=('VV', 'HH')))
    window._show_isar_workspace()
    pick(first)
    press(window.btn_isar_image)
    on_canvas('ISAR', POINTS)
    captions('ISAR')
    p.text('window, ISAR: status', status())
    p.value('window, ISAR: color limits', window._isar_meshes[0].get_clim())
    p.check('window, ISAR: the image is current', window._isar_figure_is_current())

with p.step('window: settings'):
    more = window.isar_advanced
    changes = {    # name: what the user does, the same choices in a script, where the targets then are
        'accurate': (lambda: choose(window.combo_isar_recon, 'Accurate'), {'reconstruction': 'accurate'}, (1, 1)),
        'recommended, Blackman, in metres': (
            lambda: (choose(window.combo_isar_recon, 'Recommended'), choose(window.combo_isar_window, 'Blackman'),
                     choose(window.combo_isar_units, 'm')),
            {'reconstruction': 'auto', 'window': 'Blackman', 'length_unit': 'm'}, (1, 1)),
        'backprojection of a limited scene': (
            lambda: (choose(window.combo_isar_recon, 'Coherent back'),
                     enter(more.scene, (more.x_half, .45), (more.y_half, .4))),
            {'reconstruction': 'backprojection', 'scene_half_extent_m': (.45, .4)}, (1, 1)),
        'fast, mirrored cross-range': (
            lambda: (choose(window.combo_isar_recon, 'Fast'), window.chk_isar_flip_x.setChecked(True)),
            {'reconstruction': 'fast', 'flip_x': True}, (-1, 1)),
        'mirrored both ways, 9 to 11.5 GHz': (
            lambda: (window.chk_isar_flip_y.setChecked(True), enter(
                window.chk_isar_freq_band, (window.spin_isar_freq_min, 9), (window.spin_isar_freq_max, 11.5))),
            {'flip_y': True, 'frequency_indices': np.arange(10, 36)}, (-1, -1)),
        'on an azimuth grid': (
            lambda: enter(window.chk_isar_az_interp, (window.spin_isar_az_min, -5), (window.spin_isar_az_max, 5),
                          (window.spin_isar_az_step, .2)),
            {'azimuth_target_degrees': np.linspace(-5, 5, 51)}, (-1, -1))}
    script = {'length_unit': 'in'}
    for name, (change, option, (sign_x, sign_y)) in changes.items():
        change()
        p.pump(ready)
        p.check(f'window, {name}: the old image is marked out of date', not window._isar_figure_is_current())
        press(window.btn_isar_apply)
        on_canvas(name, [(sign_x * x, sign_y * y, size) for x, y, size in POINTS])
        captions(name)
        p.text(f'window, {name}: status', status())
        script.update(option)
        band, = form(sector, **script)
        (_x, _y, level), = canvas_images()
        expected = 20 * np.log10(np.maximum(band['magnitude'], 1e-6))
        p.check(f'window, {name}: the canvas shows what a script forms', level.shape == expected.shape
                and abs(level - expected)[expected > -80].max() < 1e-3)
    for option in (window.chk_isar_flip_x, window.chk_isar_flip_y, window.chk_isar_freq_band,
                   window.chk_isar_az_interp, more.scene):
        option.setChecked(False)
    choose(window.combo_isar_window, 'Hanning')
    choose(window.combo_isar_units, 'in')

with p.step('window: panels, aperture and scales'):
    pick(first, pols=(0, 1), elevations=(0, 1))
    press(window.btn_isar_image)
    captions('four panels')
    images = canvas_images()
    p.value('window, four panels: peak dB', [level.max() for _x, _y, level in images])
    # HH was stored at half the VV field.
    p.check('window, four panels: HH is 6.02 dB below VV', all(
        abs((a - b)[a > -40] - 20 * np.log10(2)).max() < 1e-3 for (_, _, a), (_, _, b) in (images[::2], images[1::2])),
        [level.max() for _x, _y, level in images])
    pick(first)
    window.spin_isar_ap_width.setValue(8)
    window.chk_isar_aperture.setChecked(True)     # redraws at once
    p.pump(ready)
    press(window.btn_isar_apply)
    on_canvas('aperture of 8 deg', POINTS)
    p.text('window, aperture of 8 deg: status', status())
    window.chk_isar_aperture.setChecked(False)
    p.pump(ready)
    press(window.btn_isar_image)
    window.btn_isar_peak_scale.click()
    p.pump()
    p.value('window: color limits after Peak - 40 dB', window._isar_meshes[0].get_clim())
    (_x, _y, decibels), = canvas_images()
    choose(window.combo_plot_scale, 'Linear')
    press(window.btn_isar_image)
    (_x, _y, linear), = canvas_images()
    captions('linear scale')
    p.value('window, linear scale: strongest pixels', linear.max(axis=1))
    loud = decibels > -60
    p.check('window, linear scale: levels are 10^(dB/10)',
            np.allclose(10 * np.log10(linear[loud]), decibels[loud], atol=1e-3))
    window.combo_plot_scale.setCurrentIndex(window.combo_plot_scale.findData('dbsm'))

with p.step('window: full circle and composite'):
    f, turn = np.linspace(1.5, 3, 16), np.arange(0, 360, 1.5)
    pick(load('full circle', grid(turn, f, point_targets(turn, [0.], f, ('VV',)), extra=GHOST)))
    enter(more.scene, (more.x_half, .85), (more.y_half, .85))
    press(window.btn_isar_image)
    captions('full circle')
    p.text('window, full circle: status', status())
    (x, y, level), = canvas_images()
    truth = 20 * np.log10(abs(rings(f, BODY, x, y)))
    p.value('window, full circle: strongest pixels dB', np.maximum(level.max(axis=0), -60))
    p.check('window, full circle: levels match the exact rings', abs(level - truth)[truth > -40].max() < .1,
            abs(level - truth)[truth > -40].max())
    f, turn = np.linspace(4.5, 5.5, 13), np.arange(0, 360, .5)
    places = [(0, 0, 1), (.6, .1, .8), (-.45, .3, .5), (.2, -.55, .6)]
    body = field(turn, f, [(-y, -x, size) for x, y, size in places])
    pick(load('ten degree looks', grid(turn, f, body, extra=GHOST)))
    choose(window.combo_isar_units, 'ft')
    enter(more.scene, (more.x_half, .7), (more.y_half, .7), (more.side, 256))
    press(window.btn_isar_composite)
    on_canvas('composite', places, within_m=.015)
    captions('composite')
    p.text('window, composite: status', status())
    window._show_mask_cut()
    panel = window._mask_cut_panel
    p.pump(lambda: not panel.runner.busy, what='the mask source')
    p.text('window: Mask Cut on a composite', panel.details.text())
    panel.close_button.click()
    more.scene.setChecked(False)
    choose(window.combo_isar_units, 'in')


def outline(shape, *points):
    """Open Mask Cut on the image and draw with the mouse, in the units of the plot."""
    window.btn_mask_cut.click()
    panel = window._mask_cut_panel
    p.pump(lambda: not panel.runner.busy, what='the mask source')
    choose(panel.shape, shape)
    if shape == 'Rectangle':
        mouse(panel.ax, points[0], points[2])
    else:
        for point in (*points, points[0]):
            mouse(panel.ax, point)
    return panel


def add_cuts(panel, control):
    """Press a button that adds cut datasets. The new ones, which the window selects."""
    control.click()
    p.pump(lambda: not panel.runner.busy, what='the cut datasets')
    p.pump(ready)
    return window._selected_datasets()


with p.step('window: Mask Cut'):
    source = load('three', scene)
    pick(source)
    press(window.btn_isar_image)
    (x, y, level), = canvas_images()
    p.value('window, Mask Cut: strongest pixels before, dB', np.maximum(level.max(axis=0), -60))
    corners = [(x_ / .0254, y_ / .0254) for x_, y_ in CUT]
    panel = outline('Polygon', *corners)
    p.text('window, Mask Cut: ready', panel.details.text())
    p.check('window, Mask Cut: the outline is where it was drawn',
            np.allclose(panel.vertices, corners, atol=.02), panel.vertices)
    p.files.append(p.work / 'outline.csv')
    panel.save_button.click()
    p.text('window, Mask Cut: mask saved', panel.message.text())
    (name, kept), = add_cuts(panel, panel.finish)
    p.text('window, Mask Cut: include', f'{name} | {status()}')
    p.value('window, Mask Cut: include samples', kept.rcs)
    (x, y, level), = canvas_images()
    p.value('window, Mask Cut: strongest pixels of the include image, dB', np.maximum(level.max(axis=0), -60))
    inside = (x[:, None] > .14) & (x[:, None] < .46) & (y > .06) & (y < .34)
    p.check('window, Mask Cut: only the outlined target is left',       # it was -1.94 dB
            abs(level[inside].max() + 1.94) < .5 and level[:, abs(y - .2) > .25].max() < -20, level[inside].max())

    pick(source)
    press(window.btn_isar_image)
    panel = outline('Rectangle', *box(0, 0, 1, 1))
    p.files.append(p.work / 'outline.csv')
    panel.load_button.click()
    p.check('window, Mask Cut: a loaded mask is the drawn one', np.allclose(panel.vertices, corners, atol=.02))
    p.text('window, Mask Cut: mask loaded', ' | '.join(
        [panel.shape.currentText(), panel.operation.currentText(), panel.message.text()]))
    cuts = add_cuts(panel, panel.comparison)
    p.text('window, Mask Cut: comparison set', ', '.join(name for name, _grid in cuts))
    p.check('window, Mask Cut: the comparison set adds up to the data',
            abs(sum(cut.rcs for _name, cut in cuts[-2:]) - CUT_DATA).max() < 1e-5, len(cuts))

    panel = outline('Rectangle', *corners)
    panel.operation.setCurrentIndex(1)
    (name, rest), = add_cuts(panel, panel.finish)
    p.text('window, Mask Cut: exclude', name)
    p.value('window, Mask Cut: exclude samples', rest.rcs)
    p.check('window, Mask Cut: include and exclude add up to the data', abs(kept.rcs + rest.rcs - CUT_DATA).max() < .02,
            abs(kept.rcs + rest.rcs - CUT_DATA).max())
    (x, y, level), = canvas_images()
    p.value('window, Mask Cut: strongest pixels of the exclude image, dB', np.maximum(level.max(axis=0), -60))
    p.check('window, Mask Cut: the outlined target is gone', level[inside].max() < -20 and abs(level.max()) < .5,
            (level[inside].max(), level.max()))

with p.step('window: compare images and measure'):
    p.text('window: image comparison button', 'present' if window.btn_image_compare else 'missing')
    pick(first, pols=(0, 1))
    press(window.btn_isar_image)
    window._show_image_comparison()
    dialog = window._image_comparison_dialog
    runners = (dialog._runner, dialog._summary_runner, *dialog._capture_runners.values())

    def statistics():
        """The numbers under the difference image, once they are ready."""
        p.pump(lambda: dialog.result is not None and not any(runner.busy for runner in runners), what='the comparison')
        return [dialog._summary_stats[key]
                for key in ('pixels', 'mean_delta', 'rms_delta', 'minimum_delta', 'maximum_delta')]
    p.value('window, comparison: statistics', statistics())
    p.text('window, comparison: summary', dialog.summary.text())
    p.text('window, comparison: notes', dialog.advisory.text())
    delta = dialog.result['difference'][dialog.result['a'] > -60]
    p.value('window, comparison: A - B dB, smallest and largest where A is above -60 dB', [delta.min(), delta.max()])
    p.check('window, comparison: VV is 6.02 dB above HH', abs(delta - 20 * np.log10(2)).max() < 1e-3)
    dialog.swap()
    p.value('window, comparison: statistics after the swap', statistics())
    choose(dialog.combo_mode, 'Relative')
    p.value('window, comparison: statistics relative to each peak', statistics())
    dialog.close()
    p.pump()

    # Two clicks with the ruler, from the middle to the second target.
    window.btn_measure.click()
    p.pump()
    ruler = next(tool for tool in window.findChildren(ImageMeasurement) if tool.isVisible())
    x, y, _size = POINTS[1]
    for spot in ((0, 0), (x / .0254, y / .0254)):
        mouse(window._isar_meshes[0].axes, spot)
    p.text('window, measure: what is reported', ', '.join(f'{name} [{unit}]' for name, _value, unit in ruler.rows))
    found = {name: float(value) for name, value, _unit in ruler.rows}
    p.check('window, measure: distance to the second target in inches',
            abs(found['Distance'] - np.hypot(x, y) / .0254) < .01, ruler.readout.text())
    ruler.clear_button.click()

with p.step('window: moving aperture and Auto Plot'):
    pick(first)
    press(window.btn_isar_image)
    controls, bar = window._plot_controls_by_tab['isar'], window.plot_slider

    def settled():
        return not bar._debounce.isActive() and window._slider_request is None and ready()
    controls['slider'].click()
    choose(bar.combo_axis, 'Azimuth')
    bar.band_width.setValue(8)
    choose(bar.step_mode, 'Advance one acquired')
    p.pump(settled, what='the slider')
    bar.slider.setValue(16)     # looks -2 to 6, whose image is turned by their middle, 2 degrees
    p.pump(settled, what='the slider')
    c, s = np.cos(np.radians(2)), np.sin(np.radians(2))
    on_canvas('looks -2 to 6 by slider', [(x * c - y * s, x * s + y * c, size) for x, y, size in POINTS])
    p.text('window, looks -2 to 6 by slider: labels', f'{bar.value_label.text()} | {bar.sequence_note.text()}')
    captions('looks -2 to 6 by slider')
    controls['slider'].click()
    window.list_az.selectAll()
    controls['auto_plot'].setChecked(True)
    window.list_pol.item(1).setSelected(True)
    window.list_pol.item(0).setSelected(False)
    p.pump(lambda: not window._autoplot_timer.isActive() and ready(), what='Auto Plot')
    on_canvas('HH by Auto Plot', [(x, y, .5 * size) for x, y, size in POINTS])
    captions('HH by Auto Plot')
    controls['auto_plot'].setChecked(False)

with p.step('window: azimuth against down range'):
    pick(first)
    window._plot_controls_by_tab['isar']['az_vs_range'].click()
    p.pump(lambda: not getattr(window, '_ordinary_plot_pending', False), what='the range map')
    p.text('window, azimuth against down range: captions', ' | '.join(
        [window.plot_ax.get_title(), window.plot_ax.get_xlabel(), window.plot_ax.get_ylabel(), status()]))
    shown, = window.plot_ax.images
    level = np.ma.filled(shown.get_array(), np.nan).astype(float)     # [range, azimuth]
    low, high = shown.get_extent()[2:]
    down = (low + (np.arange(len(level)) + .5) * (high - low) / len(level)) * .0254
    p.value('window, azimuth against down range: levels dB', np.maximum(level[::2], -60))
    taper = TAPERS['Hanning'](len(F))
    truth = 20 * np.log10(abs(np.exp(4j * np.pi / C * np.outer(down, F)) @ (taper * samples).T) / taper.sum())
    p.check('window, azimuth against down range: every look is its exact range profile',
            abs(level - truth)[truth > -40].max() < .01, abs(level - truth)[truth > -40].max())

with p.step('window: sweep through 0/360'):
    turn, f = np.arange(0, 360, .5), np.linspace(9, 11, 21)
    for name, az in (('open sweep', turn), ('sweep that stores 0 and 360', np.append(turn, 360))):
        pick(load(name, grid(az, f, field(az, f))))
        enter(window.chk_isar_aperture, (window.spin_isar_ap_center, 0), (window.spin_isar_ap_width, 12))
        p.pump(ready)
        press(window.btn_isar_image)
        drawn = 'drawn' if window._isar_figure_is_current() else 'not drawn'
        p.text(f'window, 12 deg around 0 of the {name}', f'{drawn} | {status()}')
        if az is turn:                  # half-degree steps cost Fast PFA .43 dB
            on_canvas(f'12 deg around 0 of the {name}', POINTS, within_db=.6)
    pick(first)      # the whole circle would be drawn as soon as the aperture is off
    window.chk_isar_aperture.setChecked(False)
    p.pump(ready)

with p.step('window: refused selections'):
    power = RcsGrid(AZ, [0.], F, ['VV'], rcs_power=abs(samples[:, None, :, None]) ** 2, units=dict(UNITS))
    pick(load('power only', power))
    press(window.btn_isar_image)
    p.text('window: power-only data', status())
    pick(first)
    for case, listing, kept in (('one frequency', window.list_freq, True), ('one azimuth', window.list_az, True),
                                ('no azimuth', window.list_az, False)):
        listing.clearSelection()
        if kept:
            listing.item(0).setSelected(True)
        press(window.btn_isar_image)
        p.text(f'window: {case}', status())
        listing.selectAll()
p.finish()
