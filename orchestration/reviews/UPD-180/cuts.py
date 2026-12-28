"""Random scenes, random masks: are the samples of a cut those of the targets inside the mask? (UPD-180)

    python cuts.py CHECKOUT [cases] [seed] [kinds,...]

The field of every target is exact, so the field of those inside the mask alone is known. The targets keep some
resolution cells away from the boundary, as a sharp boundary cannot separate better than the image resolves. The error is
stated in dB below the targets inside (for Include) in the middle 60% of the angles and frequencies, and at their ends.
Noise inside the mask can't be told from targets: its share is reckoned with. WEIGHT=0.1 tries another weight of the cells
outside the supported area (before the correction), SIZE=3 takes three times as many looks and more frequencies, and SCENE=1
enters a scene for every cut that holds all of its targets.
"""
import os
import sys
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(name, '1')
sys.path.insert(0, sys.argv[1])
import numpy as np
from matplotlib.path import Path as Outline
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar import masking
from GRIM_Backend.scripting import api

if os.environ.get('WEIGHT'):
    from GRIM_Backend.isar import mask_operator
    mask_operator._OUTSIDE_WEIGHT = float(os.environ['WEIGHT'])
C = 299_792_458.
larger = float(os.environ.get('SIZE') or 1)
cases = int(sys.argv[2]) if len(sys.argv) > 2 else 6
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
started = time.time()
right = wrong = 0
KINDS = dict(narrow=(4, 15), medium=(15, 45), wide=(45, 85), quarter=(95, 200), circle=(360, 360), noise=(8, 40), uneven=(8, 40), outside=(8, 30), holes=(8, 40))


def say(good, text):
    global right, wrong
    right, wrong = right + bool(good), wrong + (not good)
    if not good:
        print('WRONG', text, flush=True)


def db(value):
    return 10 * np.log10(np.nanmean(np.abs(value) ** 2))


def edge(points, corners):
    """The distance of each point to the outline."""
    a, b = corners, np.roll(corners, -1, axis=0)
    along = np.clip(((points[:, None] - a) * (b - a)).sum(2) / ((b - a) ** 2).sum(1), 0, 1)
    return np.linalg.norm(points[:, None] - (a + along[..., None] * (b - a)), axis=2).min(1)


for kind in (sys.argv[4].split(',') if len(sys.argv) > 4 else KINDS):
    low, high = KINDS[kind]
    middles, ends, others, refused, seconds = [], [], [], [], []
    for number in range(cases):
        rng = np.random.default_rng([seed, sorted(KINDS).index(kind), number])
        f0, band = rng.choice([4., 8., 9.5]), rng.choice([.1, .3, .6])
        f = np.linspace(f0, f0 * (1 + band), int(rng.integers(41, 82) * larger ** .7)) * 1e9
        span = rng.uniform(low, high)
        el = float(rng.choice([0., 0., 20.]))
        cos = np.cos(np.radians(el))
        cell = np.array([C / (2 * f.mean() * np.radians(min(span, 90.)) * cos), C / (2 * (f[-1] - f[0]) * cos)])
        # enough looks that the picture is at least 14 cells wide
        count = int(np.clip(span / 180 * np.pi * f[-1] * 4 * cos / C * 9 * (cell[0] if span < 40 else 1.6 * cell.max()), 41, 721) * larger)
        az = np.linspace(-span / 2, span / 2, count) + (rng.uniform(-90, 90) if span < 100 else 0.)
        if kind == 'circle':
            az = np.arange(count) * 360. / count
        if kind == 'uneven':
            az[1:-1] += rng.uniform(-.25, .25, count - 2) * span / (count - 1)
        k = 4 * np.pi * f / C * cos
        middle = np.radians(az.mean()) if kind != 'circle' else 0.
        half = np.array([C / (4 * f[-1] * np.radians(np.max(np.diff(az))) * cos), C / (4 * (f[1] - f[0]) * cos)])
        reach = np.minimum(half * .8, 12 * cell)
        if span > 40:
            reach[:] = np.minimum(reach, half.min() * .65)
        margin = 3. * np.maximum(cell, min(cell.max(), reach.min() / 6) if span > 60 else 0)
        # a mask of three to six corners, and targets away from its boundary
        for _ in range(2000):
            corners = int(rng.integers(3, 7))
            around = rng.uniform(-.4, .4, 2) * reach
            angles = np.sort(rng.uniform(0, 2 * np.pi, corners))
            shape = around + (rng.uniform(.25, .8, corners) * np.array([np.cos(angles), np.sin(angles)])).T * reach
            places = rng.uniform(-1, 1, (12, 2)) * reach
            # distances in cells
            keep = edge(places / margin, shape / margin) > 1
            inside = Outline(np.vstack((shape, shape[:1]))).contains_points(places) & keep
            outside = keep & ~Outline(np.vstack((shape, shape[:1]))).contains_points(places)
            if inside.sum() >= 1 and outside.sum() >= 1:
                break
        else:
            continue
        places = np.vstack((places[inside][:2], places[outside][:3]))
        mine = np.arange(len(places)) < min(2, inside.sum())
        size = rng.uniform(.3, 1., len(places)) * np.exp(2j * np.pi * rng.random(len(places)))
        if kind == 'outside':                       # a target that an entered scene leaves out
            places = np.vstack((places, [[0., .97 * half[1]]] if half[1] > reach[1] * 1.3 else [[.97 * half[0], 0.]]))
            mine, size = np.append(mine, False), np.append(size, 1.)
        a = np.radians(az) - middle
        each = [v * np.exp(-1j * k * (x * np.sin(a) + y * np.cos(a))[:, None]) for (x, y), v in zip(places, size)]
        wanted, whole = sum(e for e, m in zip(each, mine) if m), sum(each)
        amount = 0.
        if kind == 'noise':
            amount = rng.choice([.03, .3])
            whole = whole + amount * (rng.normal(size=whole.shape) + 1j * rng.normal(size=whole.shape)) / np.sqrt(2)
        if kind == 'holes':
            whole = whole.copy()
            whole[rng.integers(5, count - 8):][:3, rng.integers(3, len(f) - 6):][:, :3] = np.nan
        grid = RcsGrid(az, [el], f / 1e9, ['VV'], rcs=whole[:, None, :, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz'))
        label = f'{kind} {number}: {len(az)} looks over {span:.1f} deg, {len(f)} from {f[0] / 1e9:g} to {f[-1] / 1e9:.2f} GHz, el {el:g}, {mine.sum()} of {len(mine)} targets inside'
        begun = time.time()
        try:
            options = dict(aperture_mode='coherent', retain_complex=True)
            if kind == 'outside' or os.environ.get('SCENE'):
                options['scene_half_extent_m'] = tuple(reach * 1.05)
            images = api.form_isar(grid, **options)[0]
            recipe = {'dataset': grid, 'bands': [list(range(len(az)))], 'freq_indices_sorted': list(range(len(f))), 'freq_hz': f, 'elev_idx': 0, 'pol_idx': 0,
                      'elevation_deg': el, 'window_name': 'Hanning', 'recon': 'auto', 'unit_name': 'm', 'flip_x': False, 'flip_y': False}
            image = masking.image_from_band(images[0], recipe)
            turned = np.radians(images[0]['image_contract']['look_center_degrees']) - middle
            turn = np.array([[np.cos(turned), -np.sin(turned)], [np.sin(turned), np.cos(turned)]])
            (_, inner), (_, outer) = masking.comparison_cuts(image, [tuple(p) for p in shape @ turn.T], name='cut')
        except ValueError as error:
            refused.append(str(error)[:110])
            continue
        seconds.append(time.time() - begun)
        inner, outer = inner.rcs[:, 0, :, 0], outer.rcs[:, 0, :, 0]
        order = np.argsort(az)
        middle_part = np.zeros(whole.shape, bool)
        middle_part[(slice(None) if kind == 'circle' else slice(count // 5, -(count // 5))), len(f) // 5:-(len(f) // 5)] = True
        level = db(wanted)
        middles.append(db(np.where(middle_part, inner - wanted, np.nan)) - level)
        ends.append(db(np.where(middle_part, np.nan, inner - wanted)) - level)
        noise = whole - sum(each)
        others.append(db(np.where(middle_part, outer - noise - (sum(each) - wanted), np.nan)) - level)
        say(np.nanmax(abs(inner + outer - whole)) < 2e-6 and np.array_equal(np.isnan(inner), np.isnan(whole)), f'{label}: Include plus Exclude differ from the source by {np.nanmax(abs(inner + outer - whole)):.1e}')
        area = abs(np.sum(shape[:, 0] * np.roll(shape[:, 1], -1) - shape[:, 1] * np.roll(shape[:, 0], -1))) / 2
        share = 10 * np.log10(max(amount ** 2 * min(1., area / (4 * half.prod())), 1e-30)) - level         # the noise that belongs to the mask
        allowed = 10 * np.log10(10 ** (-18 / 10) + 10 ** ((share + 3) / 10))
        say(middles[-1] < allowed, f'{label}: Include is {middles[-1]:.1f} dB off in the middle' + (f', the noise in the mask is {share:.1f} dB' if amount else ''))
    text = f'{kind:8s} {len(middles):3d} cuts'
    if middles:
        text += (f': error of Include in the middle, median {np.median(middles):.1f} and worst {max(middles):.1f} dB; at the ends {np.median(ends):.1f} and {max(ends):.1f} dB; '
                 f'{np.median(seconds):.1f} to {max(seconds):.1f} s')
    print(text + (f'; {len(refused)} refused: {sorted(set(refused))[0]}' if refused else ''), flush=True)
print(f'=== {right} right, {wrong} wrong, {time.time() - started:.0f} s, {os.path.basename(os.path.normpath(sys.argv[1]))}, {cases} cases, seed {seed}', flush=True)
