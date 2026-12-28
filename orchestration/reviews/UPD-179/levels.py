"""One point target at a random place of a random sweep: does the default ISAR image show it, there, at its level, and once? (UPD-179)

    python levels.py CHECKOUT [cases] [seed] [method or -] [kinds,...]

The samples are exact. The truth is worked out here, not with GRIM's code: a target can be read right where every
look of the sector sees it within half a period of the azimuth and frequency steps. For some pixels the image is also
compared with the plain sum over all samples, which is what a coherent image is by definition.
"""
import os
import sys
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(name, '1')
sys.path.insert(0, sys.argv[1])
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.scripting import api

C = 299_792_458.
cases = int(sys.argv[2]) if len(sys.argv) > 2 else 40
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
method = sys.argv[4].strip('-') if len(sys.argv) > 4 else ''  # empty: whatever GRIM takes by itself
started = time.time()
right = wrong = 0
found = {}


def say(good, text):
    global right, wrong
    right, wrong = right + bool(good), wrong + (not good)
    if not good:
        print('WRONG', text, flush=True)


def hann(n):
    return .5 - .5 * np.cos(2 * np.pi * np.arange(n) / (n - 1))


def sees(x, y, half, across, along):
    """The largest use of the two limits by any look from -half to +half (rad); up to 1 the target can be read right."""
    psi = np.linspace(-half, half, 2001)
    return max(np.max(abs(x * np.cos(psi) - y * np.sin(psi))) / across, np.max(abs(x * np.sin(psi) + y * np.cos(psi))) / along)


KINDS = dict(narrow=(3, 20), medium=(20, 45), wide=(45, 88), composite=(21, 170), quarter=(90, 200), circle=(360, 360),
             gap=(8, 60), uneven=(5, 40))
for kind, (low, high) in KINDS.items():
    if len(sys.argv) > 5 and kind not in sys.argv[5].split(','):
        continue
    levels, places, sums, others, areas = [], [], [], [], []
    for number in range(cases):
        rng = np.random.default_rng([seed, sorted(KINDS).index(kind), number])
        f0, band = rng.choice([2., 8., 9.5]), rng.choice([.08, .4, 1.2])
        f = np.linspace(f0, f0 * (1 + band), rng.integers(31, 101)) * 1e9
        span = rng.uniform(low, high)
        count = int(rng.integers(31, 121)) if span < 90 else int(rng.integers(181, 361))
        el = float(rng.choice([0., 0., 25.]))
        center = float(rng.uniform(-180, 180))
        az = center + np.linspace(-span / 2, span / 2, count)
        if kind == 'circle':
            az = np.arange(count) * 360. / count
            center = 0.
        if kind == 'uneven':
            az[1:-1] += rng.uniform(-.2, .2, count - 2) * span / (count - 1)
        if kind == 'gap':                                      # a sector and a band are missing
            keep = np.ones(count, bool)
            keep[count // 2:count // 2 + max(3, count // 12)] = False
            az = az[keep]
        step = np.radians(np.median(np.diff(az)) if kind == 'gap' else np.mean(np.diff(az)))
        scale = C / (4 * np.cos(np.radians(el)))
        across, along = scale / (f[-1] * step), scale / (f[1] - f[0])
        mode = 'composite' if kind == 'composite' else 'coherent'
        half = np.radians(5. if mode == 'composite' else span / 2)
        # a place inside, in the frame of the image
        for _ in range(10000):
            x, y = rng.uniform(-1.4, 1.4) * across, rng.uniform(-1.4, 1.4) * along
            if mode == 'composite' or kind == 'circle' or span >= 90:
                if np.hypot(x, y) < .97 * min(across, along) / (1 if mode == 'composite' or kind == 'circle' else np.sqrt(1)):
                    if mode == 'composite' or max(abs(x), abs(y)) < .69 * min(across, along):
                        break
            elif sees(x, y, half, across, along) < .97:
                break
        middle = 0. if kind == 'circle' or mode == 'composite' else np.radians(np.mean(az) if kind != 'gap' else np.mean(az))
        a = np.radians(az)
        # image axes: x across, y along the line of sight of the middle look
        px, py = x * np.cos(middle) + y * np.sin(middle), -x * np.sin(middle) + y * np.cos(middle)
        k = 4 * np.pi * f / C * np.cos(np.radians(el))
        s = np.exp(-1j * k * (px * np.sin(a) + py * np.cos(a))[:, None])
        grid = RcsGrid(az, [el], f / 1e9, ['VV'], rcs=s[:, None, :, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz'))
        options = dict(reconstruction=method) if method else {}
        label = f'{kind} {number}: {len(az)} looks over {span:.1f} deg, {len(f)} from {f[0] / 1e9:g} to {f[-1] / 1e9:.2f} GHz, el {el:g}, target ({x:.3f}, {y:.3f}) m'
        try:
            images = api.form_isar(grid, aperture_mode=mode, retain_complex=mode == 'coherent', **options)[0]
        except Exception as error:
            say(False, f'{label}: {type(error).__name__}: {error}')
            continue
        image = images[0]
        level = np.nan_to_num(np.asarray(image['magnitude'], float))
        gx, gy = np.asarray(image['x_range']), np.asarray(image['y_range'])
        # the target in the frame of the image, from its own statement of the center
        turn = np.radians(image['image_contract']['look_center_degrees']) if mode == 'coherent' else 0.
        tx, ty = px * np.cos(turn) - py * np.sin(turn), px * np.sin(turn) + py * np.cos(turn)
        inside = gx[0] <= tx <= gx[-1] and gy[0] <= ty <= gy[-1]
        if not inside:
            say(False, f'{label}: not in the image, which reaches {gx[-1]:.3f} by {gy[-1]:.3f} m')
            continue
        width = np.array([C / (2 * f.mean() * np.radians(min(span, 10. if mode == 'composite' else 180.))), C / (2 * (f[-1] - f[0]))]) / np.cos(np.radians(el))
        close = (abs(gx[:, None] - tx) <= max(width[0], 2 * (gx[1] - gx[0]))) & (abs(gy[None, :] - ty) <= max(width[1], 2 * (gy[1] - gy[0])))
        peak = np.unravel_index(np.argmax(np.where(close, level, 0)), level.shape)
        height = 20 * np.log10(level[peak])
        # in resolution cells, but at least half a pixel is allowed: the peak lies on a pixel
        away = max(max(0., abs(gx[peak[0]] - tx) - .51 * (gx[1] - gx[0])) / width[0], max(0., abs(gy[peak[1]] - ty) - .51 * (gy[1] - gy[0])) / width[1])
        # everything farther than some resolution cells away (in every direction, as the lobes of a wide sector lie obliquely)
        cell = max(width) if mode == 'composite' or span > 60 else None
        far = (np.hypot(gx[:, None] - tx, gy[None, :] - ty) > 4 * cell) if cell else ((abs(gx[:, None] - tx) > 4 * width[0]) | (abs(gy[None, :] - ty) > 4 * width[1]))
        outside = 0.
        if image.get('supported_area') is not None:            # only what the plot shows
            try:
                from GRIM_Backend.isar.support import is_supported
                shown = is_supported(gx, gy, image['supported_area']['limits'], image['supported_area']['sector_degrees'])
                far &= shown
                # the same area from the definition above, at random places
                for _ in range(40):
                    i, j = rng.integers(len(gx)), rng.integers(len(gy))
                    use = sees(gx[i], gy[j], half, across, along)
                    if abs(use - 1) > .02 and kind not in ('gap', 'uneven'):
                        areas.append(bool(shown[i, j]) == (use < 1))
            except ImportError:
                pass
        other = 20 * np.log10(max(level[far].max(), 1e-9)) if far.any() else -180.
        levels.append(height); places.append(away); others.append(other)
        # a full circle has the sharpest spot, so the four pixels around it can all miss its top by a little more
        say((-.7 if kind == 'circle' else -.2) <= height <= .06, f'{label}: level {height:.2f} dB')
        say(away <= .3, f'{label}: {away:.2f} resolution cells away')
        if mode == 'coherent' and image.get('complex_image') is not None:
            # GRIM makes an image of its own of each sector between two gaps
            used = np.array([np.min(abs((np.asarray(image['az_values']) - one + 180) % 360 - 180)) < 1e-6 for one in az])
            weights = np.zeros(len(az))
            weights[used] = 1. if kind == 'circle' else hann(used.sum())
            taper = np.outer(weights, hann(len(f)))
            physical = api.physical_coefficients(image['complex_image'], gx, gy, image['image_contract'])
            i, j = np.r_[peak[0], rng.integers(len(gx), size=12)], np.r_[peak[1], rng.integers(len(gy), size=12)]
            b = a - turn
            total = np.array([(taper * s * np.exp(1j * k * (gx[m] * np.sin(b) + gy[n] * np.cos(b))[:, None])).sum() for m, n in zip(i, j)]) / taper.sum()
            gap = abs(physical[i, j] - total).max()
            sums.append(gap)
            if not method:
                say(gap < 2e-3, f'{label}: {gap:.2e} away from the plain sum')
    if levels:
        print(f'{kind:10s} {len(levels):3d} images: level {min(levels):6.2f} to {max(levels):5.2f} dB, at most {max(places):.2f} resolution cells away, highest false spot '
              f'{max(others):.1f} dB' + (f', {max(sums):.1e} from the plain sum' if sums else '') + (f', shown area right at {sum(areas)} of {len(areas)} places' if areas else ''), flush=True)
        if areas:
            say(all(areas), f'{kind}: the shown area differs from the definition at {len(areas) - sum(areas)} places')
print(f'=== {right} right, {wrong} wrong, {time.time() - started:.0f} s, {os.path.basename(os.path.normpath(sys.argv[1]))}, {cases} cases, seed {seed}, method {method or "default"}', flush=True)
