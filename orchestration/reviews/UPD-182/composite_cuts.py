"""Random scenes and masks, cut on a Composite: are the samples those of the targets inside? Is a saved mask at the same place on ISAR? (UPD-182)

    python composite_cuts.py CHECKOUT [cases] [seed] [kinds,...]

The field of every target is exact. The kind "few" has fewer looks than its targets need (LOOKS=0.5 of the others): targets fold over each other, on the image as
in the cut, so its levels are only reported. Each case has its own axes (declared body axes or not), time convention, unit, flips, elevation, and order of azimuths. Where a target must stand on the plot follows from the flips alone; with LOOK=1 the image itself is formed and has to
show it there. The mask is drawn on the Composite and saved, the cut is compared with the exact field of the targets inside, and the same
file is loaded on an ISAR image of the same sweep, and of a part of it that looks from another side, and cut there. FROM=coherent draws
and saves the mask on ISAR, for the version before.
"""
import os
import sys
import tempfile
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(name, '1')
sys.path.insert(0, sys.argv[1])
import numpy as np
from matplotlib.path import Path as Outline
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar import masking
from GRIM_Backend.isar.mask_geometry import load_mask, save_mask
from GRIM_Backend.isar.source_frame import VEHICLE_FRAME
from GRIM_Backend.scripting import api

C = 299_792_458.
cases = int(sys.argv[2]) if len(sys.argv) > 2 else 6
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
look = bool(os.environ.get('LOOK'))
first = os.environ.get('FROM') or 'composite'
started = time.time()
right = wrong = 0
KINDS = dict(sector=(12, 45), wide=(45, 90), quarter=(95, 200), circle=(360, 360), closed=(360, 360), seam=(12, 80), gap=(40, 200), noise=(12, 60), holes=(12, 60), few=(360, 360))
SCALES = {'m': 1., 'in': 1 / .0254, 'ft': 1 / .3048}


def say(good, text):
    global right, wrong
    right, wrong = right + bool(good), wrong + (not good)
    if not good:
        print('WRONG', text, flush=True)


def db(value):
    return 10 * np.log10(np.nanmean(np.abs(value) ** 2))


def edge(points, corners):
    a, b = corners, np.roll(corners, -1, axis=0)
    along = np.clip(((points[:, None] - a) * (b - a)).sum(2) / ((b - a) ** 2).sum(1), 0, 1)
    return np.linalg.norm(points[:, None] - (a + along[..., None] * (b - a)), axis=2).min(1)


def source(grid, rows, f, el, unit, flips, mode, **more):
    options = dict(azimuth_indices=rows, length_unit=unit, flip_x=flips[0] < 0, flip_y=flips[1] < 0, retain_complex=True, aperture_mode=mode, **more)
    band, = api.form_isar(grid, **options)[0]
    recipe = dict(dataset=grid, bands=[rows], freq_indices_sorted=list(range(len(f))), freq_hz=f, elev_idx=0, pol_idx=0, elevation_deg=el,
                  window_name='Hanning', recon='auto', unit_name=unit, flip_x=flips[0] < 0, flip_y=flips[1] < 0)
    return band, masking.image_from_band(band, recipe)


for kind in (sys.argv[4].split(',') if len(sys.argv) > 4 else KINDS):
    low, high = KINDS[kind]
    errors, loaded, turned, refused, seconds, shown, beside = [], [], [], [], [], [], []
    number = attempt = -1
    while number + 1 < cases and attempt < 20 * cases:
        attempt += 1
        rng = np.random.default_rng([seed, sorted(KINDS).index(kind), attempt])
        f0, band = rng.choice([4., 8., 9.5]), rng.choice([.15, .3, .5])
        f = np.linspace(f0, f0 * (1 + band), int(rng.integers(31, 62))) * 1e9
        span = rng.uniform(low, high)
        el = float(rng.choice([0., 0., 20., -30.]))
        cos = np.cos(np.radians(el))
        k = 4 * np.pi * f / C * cos
        cell = np.array([C / (2 * f.mean() * np.radians(min(span, 90.)) * cos), C / (2 * (f[-1] - f[0]) * cos)])
        body = min(.9, .35 * C / (4 * (f[1] - f[0]) * cos))                    # targets within +/- body in x and y
        count = int(np.clip(np.radians(span) * 4 * f[-1] * cos / C * body * 1.7, 61, 1000))
        a = np.linspace(-span / 2, span / 2, count) + rng.uniform(-170, 170)                     # directions of the canonical law, in degrees
        if kind == 'few':                                                       # half as many looks as the targets need
            count = int(count * float(os.environ.get('LOOKS') or .5))
        if kind in ('circle', 'closed', 'few'):
            a = np.arange(count + (kind == 'closed')) * 360. / count + (rng.choice([0., -180.]))
        if kind == 'seam':
            a = a - a.mean() + rng.uniform(-span / 3, span / 3)
        declared, minus = rng.random() < .5, rng.random() < .4
        unit = str(rng.choice(list(SCALES)))
        flips = np.array([rng.choice([1, 1, -1]), rng.choice([1, 1, -1])])
        margin = 3. * np.array([max(cell), max(cell)])
        for _ in range(4000):
            corners = int(rng.integers(3, 7))
            angles = np.sort(rng.uniform(0, 2 * np.pi, corners))
            shape = rng.uniform(-.5, .5, 2) * body + (rng.uniform(.3, .9, corners) * np.array([np.cos(angles), np.sin(angles)])).T * body
            places = rng.uniform(-1, 1, (14, 2)) * body
            clear = edge(places / margin, shape / margin) > 1
            within = Outline(np.vstack((shape, shape[:1]))).contains_points(places)
            if (clear & within).sum() and (clear & ~within).sum():
                break
        else:
            continue                                   # too few resolution cells for a mask with targets on both sides
        number += 1
        places = np.vstack((places[clear & within][:2], places[clear & ~within][:3]))
        mine = np.arange(len(places)) < min(2, (clear & within).sum())
        size = rng.uniform(.3, 1., len(places)) * np.exp(2j * np.pi * rng.random(len(places)))
        # the azimuth that the file holds: the canonical angle itself, or that of the declared body axes, X toward 0 and Y toward 90 degrees
        stored = 270. - a if declared else a.copy()
        if kind == 'seam' or kind not in ('circle', 'closed', 'few') and rng.random() < .4:
            stored = np.mod(stored, 360.)
        order = np.argsort(stored, kind='stable')
        radians = np.radians(stored)
        x, y = places[:, :1].T, places[:, 1:].T
        path = -(x * np.cos(radians)[:, None] + y * np.sin(radians)[:, None]) if declared else x * np.sin(radians)[:, None] + y * np.cos(radians)[:, None]
        each = [v * np.exp(-1j * k * path[:, i:i + 1]) for i, v in enumerate(size)]
        wanted, whole = sum(e for e, m in zip(each, mine) if m), sum(each)
        amount = 0.
        if kind == 'noise':
            amount = rng.choice([.03, .2])
            whole = whole + amount * (rng.normal(size=whole.shape) + 1j * rng.normal(size=whole.shape)) / np.sqrt(2)
        if kind == 'gap':                                                                        # azimuths without samples
            whole = whole.copy()
            whole[rng.integers(len(a) // 4, len(a) // 2):][:rng.integers(3, max(4, len(a) // 5))] = np.nan
        if kind == 'holes':
            whole = whole.copy()
            whole[rng.integers(5, count - 8):][:3, rng.integers(3, len(f) - 6):][:, :3] = np.nan
        if minus:
            wanted, whole = wanted.conj(), whole.conj()
        rows = np.arange(len(order))                                                             # the file holds the azimuths in increasing order
        extra = dict(imaging_coordinate_convention=VEHICLE_FRAME) if declared else {}
        if minus:
            extra['time_convention'] = 'exp(-jwt)'
        in_radians = rng.random() < .15
        az = np.radians(stored[order]) if in_radians else stored[order]
        grid = RcsGrid(az, [el], f / 1e9, ['VV'], rcs=whole[order][:, None, :, None], units=dict(azimuth='rad' if in_radians else 'deg', elevation='deg', frequency='GHz'), extra=extra)
        wanted, whole, each = wanted[order], whole[order], [(e.conj() if minus else e)[order] for e in each]
        label = (f'{kind} {number}: {len(rows)} looks over {np.ptp(a):.1f} deg, {len(f)} from {f[0] / 1e9:g} to {f[-1] / 1e9:.2f} GHz, el {el:g}, {"declared" if declared else "plain"} axes, '
                 f'{"-jwt" if minus else "+jwt"}, {unit}, flips {flips.tolist()}, {mine.sum()} of {len(mine)} targets inside')
        scale = SCALES[unit]
        plotted = places * flips * scale                                        # a Composite stands in the axes of the data, Flip X and Flip Y mirror it
        begun = time.time()
        try:
            composite, image = source(grid, rows, f, el, unit, flips, first, **({} if look else dict(composite_side=64)))
        except ValueError as error:
            refused.append(str(error)[:110])
            continue
        formed = time.time() - begun
        if look:
            xs, ys, level = composite['x_range'], composite['y_range'], composite['magnitude']
            for (px, py), v, is_in in zip(plotted, size, mine):
                alone = min(np.hypot(*((places - [px / scale * flips[0], py / scale * flips[1]]).T)[:, np.arange(len(places)) != np.flatnonzero((plotted == (px, py)).all(1))[0]]))
                reach = 1.5 * max(abs(xs[1] - xs[0]), abs(ys[1] - ys[0]))
                near = level[np.ix_(abs(xs - px) <= reach, abs(ys - py) <= reach)]
                if alone > 6 * C / (2 * f.mean() * np.radians(10) * cos) / 2 and near.size and kind not in ('noise', 'holes'):
                    shown.append(20 * np.log10(np.nanmax(near) / abs(v)))
                    say(abs(shown[-1]) < 1.5 or kind == 'few', f'{label}: the target at {(np.array([px, py]) / scale * flips).round(2)} reads {shown[-1]:.2f} dB on the Composite where it must stand')
        order_of = np.asarray(grid.azimuths)[rows]

        def on_isar(formed):
            """The mask on an ISAR image, which is turned to its own look."""
            turn = np.radians(formed['image_contract']['look_center_degrees'])
            return shape @ np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]]) * flips * scale

        def load(formed, coherent, what):
            corners = load_mask(file, coherent)[0]
            beside.append(float(np.hypot(*(corners - on_isar(formed)).T).max() / scale))
            say(beside[-1] < 1e-6, f'{label}: {what} lies up to {beside[-1]:.3f} m beside its place')
            return corners

        with tempfile.TemporaryDirectory() as folder:
            file = os.path.join(folder, 'mask.csv')
            mask = shape * flips * scale
            if first == 'coherent':
                mask = on_isar(composite)
            try:
                begun = time.time()
                save_mask(file, image, mask)
                (_, inner), (_, outer) = masking.comparison_cuts(image, mask, name='cut')
                seconds.append(time.time() - begun)
            except ValueError as error:
                refused.append(str(error)[:110])
                continue

            def compare(result, what, into):
                """Rows of the cut in the file, and its error in the middle of the sweep and the band."""
                where = np.array([int(np.argmin(abs(np.asarray(grid.azimuths) - value))) for value in result.azimuths])
                say(np.allclose(np.asarray(grid.azimuths)[where], result.azimuths, atol=1e-9) and np.all(np.diff(result.azimuths) > 0), f'{label}: {what}: azimuths of the cut are not those of the source, increasing')
                order_in_sweep = np.argsort(np.argsort(a[order][where]))
                middle = np.zeros((len(where), len(f)), bool)
                rim = 0 if kind in ('circle', 'closed', 'few') and len(where) > .9 * len(a) - 1 else len(where) // 5
                middle[(order_in_sweep >= rim) & (order_in_sweep < len(where) - rim)] = True
                middle[:, :len(f) // 5] = middle[:, -(len(f) // 5):] = False
                got = result.rcs[:, 0, :, 0]
                into.append(db(np.where(middle, got - wanted[where], np.nan)) - db(wanted))             # what is missing stays out
                area = abs(np.sum(shape[:, 0] * np.roll(shape[:, 1], -1) - shape[:, 1] * np.roll(shape[:, 0], -1))) / 2
                room = 4 * np.prod([C / (4 * f[-1] * np.radians(span / count) * cos), C / (4 * (f[1] - f[0]) * cos)])
                share = 10 * np.log10(max(amount ** 2 * min(1., area / room), 1e-30)) - db(wanted)
                least = -15 if kind in ('gap', 'holes') else -18                          # samples are missing near the edge of what is compared
                allowed = 10 * np.log10(10 ** (least / 10) + 10 ** ((share + 3) / 10))
                say(into[-1] < allowed or kind == 'few', f'{label}: {what}: Include is {into[-1]:.1f} dB off')
                return where, got

            where, got = compare(inner, 'Composite' if first == 'composite' else 'ISAR', errors)
            total = got + outer.rcs[:, 0, :, 0]
            say(np.array_equal(np.isnan(got), np.isnan(whole[where])) and np.nanmax(abs(total - whole[where])) < 3e-6, f'{label}: Include plus Exclude are not the source')
            say(set(rows) == set(where) or kind == 'closed' and len(set(rows) - set(where)) == 1, f'{label}: the cut has {len(where)} azimuths of {len(rows)}')
            # the saved mask on ISAR: the same sweep, and a part of it that looks from another side
            try:
                formed, coherent = source(grid, rows, f, el, unit, flips, 'coherent')
                compare(masking.comparison_cuts(coherent, load(formed, coherent, 'the saved mask on ISAR'), name='cut')[0][1], 'the saved mask on ISAR', loaded)
                travel = rows[np.argsort(a[order][rows])]
                part = travel[: max(41, int(len(travel) * (.25 if span > 100 else .55)))]
                side = np.ptp(a[order][part])
                if side > 25 and kind not in ('gap', 'holes') and max(cell) / 3 > C / (2 * f.mean() * np.radians(side) * cos) / 3.2:
                    formed, coherent = source(grid, np.sort(part), f, el, unit, flips, 'coherent')
                    what = f'the saved mask on ISAR over {side:.0f} deg of the sweep'
                    compare(masking.comparison_cuts(coherent, load(formed, coherent, what), name='cut')[0][1], what, turned)
            except ValueError as error:
                refused.append('ISAR: ' + str(error)[:110])
    text = f'{kind:8s} {len(errors):3d} cuts'
    if errors:
        text += f': error of Include, median {np.median(errors):.1f} and worst {max(errors):.1f} dB, {np.median(seconds):.1f} to {max(seconds):.1f} s'
    if loaded:
        text += f'; the saved mask on ISAR {np.median(loaded):.1f} and {max(loaded):.1f} dB'
    if turned:
        text += f', from another side ({len(turned)}) {np.median(turned):.1f} and {max(turned):.1f} dB'
    if beside:
        text += f'; at most {max(beside):.1g} m beside its place'
    if shown:
        text += f'; {len(shown)} targets on the plot, {min(shown):.2f} to {max(shown):.2f} dB'
    print(text + (f'; {len(refused)} refused: {sorted(set(refused))[0]}' if refused else ''), flush=True)
print(f'=== {right} right, {wrong} wrong, {time.time() - started:.0f} s, {os.path.basename(os.path.normpath(sys.argv[1]))}, {cases} cases, seed {seed}', flush=True)
