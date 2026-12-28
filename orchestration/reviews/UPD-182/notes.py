"""Does Mask Cut tell exactly when a look does not support the mask, and is its advice right? (UPD-182, revised commit)

    python notes.py CHECKOUT [cases] [seed]

Random sweeps (sectors and circles, looks without samples, missing azimuths, elevations, declared body axes or not, units, flips) and random
masks from the center to beyond the limits. What the sentence has to say comes from the law of the field alone: at azimuth a a point (x, y)
lies x cos a - y sin a across the line of sight and x sin a + y cos a along it, one look supports c/(4 fmax da) of the first and c/(4 df) of
the second. The same file of the mask is loaded on an ISAR image of the same sweep, where the sentence has to be the same.

Then the advice: a target is put into the mask and another one near the center, only the azimuths are plotted at which all of the mask is
within the limits, and each part of them is cut. There Include has to read what it reads for the same mask and targets moved to the center.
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
cases = int(sys.argv[2]) if len(sys.argv) > 2 else 40
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
SCALES = {'m': 1., 'in': 1 / .0254, 'ft': 1 / .3048}
started, right, wrong = time.time(), 0, 0
seen, advised, levels, small, beyond_usual = {}, 0, [], [], []


def say(good, text):
    global right, wrong
    right, wrong = right + bool(good), wrong + (not good)
    if not good:
        print('WRONG', text, flush=True)


def source(grid, rows, f, el, unit, flips, mode):
    band, = api.form_isar(grid, azimuth_indices=rows, length_unit=unit, flip_x=flips[0] < 0, flip_y=flips[1] < 0, retain_complex=True, aperture_mode=mode,
                          **(dict(composite_side=96) if mode == 'composite' else {}))[0]
    return masking.image_from_band(band, dict(dataset=grid, bands=[rows], freq_indices_sorted=list(range(len(f))), freq_hz=f, elev_idx=0, pol_idx=0, elevation_deg=el,
                                              window_name='Hanning', recon='auto', unit_name=unit, flip_x=flips[0] < 0, flip_y=flips[1] < 0))


def parts_of(near):
    """The runs of neighboring looks at which this holds."""
    at = np.flatnonzero(near)
    return [each for each in np.split(at, np.flatnonzero(np.diff(at) > 1) + 1) if len(each)]


number = 0
while number < cases:
    number += 1
    rng = np.random.default_rng([seed, number])
    kind = str(rng.choice(['circle', 'circle', 'wide', 'sector', 'empty', 'missing']))
    f = np.linspace(2., rng.choice([2.6, 3., 3.4]), int(rng.choice([rng.integers(9, 20), rng.integers(20, 48)]))) * 1e9
    step = float(rng.choice([.75, 1., 1.5, 2.]))
    span = {'circle': 360., 'wide': rng.uniform(80, 200), 'sector': rng.uniform(24, 80)}.get(kind, rng.uniform(120, 300))
    a = np.arange(int(span / step)) * step + rng.uniform(-180, 0)                                # directions of the law, in degrees
    el = float(rng.choice([0., 0., 25.]))
    cos = np.cos(np.radians(el))
    declared, unit = rng.random() < .5, str(rng.choice(list(SCALES)))
    flips = np.array([rng.choice([1, 1, -1]), rng.choice([1, 1, -1])])
    scale = SCALES[unit]
    side, ahead = C / (4 * f[-1] * np.radians(step) * cos), C / (4 * (f[1] - f[0]) * cos)
    if kind == 'missing':                                                                         # single azimuths that the file does not hold
        a = np.delete(a, np.arange(2, len(a) - 2, int(rng.integers(9, 40))))
        side = C / (4 * f[-1] * np.radians(np.diff(a).mean()) * cos)
    angle, reach = rng.uniform(0, 2 * np.pi), rng.uniform(0, 1.8) * min(side, ahead)
    turn = np.sort(rng.uniform(0, 2 * np.pi, int(rng.integers(3, 7))))
    if np.diff(turn, append=turn[0] + 2 * np.pi).max() > 3.:                                       # a mask around its own center
        turn = np.arange(4) * np.pi / 2 + rng.uniform(0, 1)
    size = rng.uniform(.25, .5) * min(side, ahead)
    middle = reach * np.array([np.sin(angle), np.cos(angle)])
    corners = middle + size * np.stack([np.cos(turn), np.sin(turn)], 1)
    target, other = corners.mean(0), -.1 * middle / max(reach, 1e-9) * side * rng.uniform(.5, 1.5)
    ra = np.radians(a)[:, None]
    k = 4 * np.pi * f / C * cos
    field = lambda p: np.exp(-1j * k * (p[0] * np.sin(ra) + p[1] * np.cos(ra)))
    alone = field(target)
    whole = alone + field(other)
    alive = np.ones(len(a), bool)
    if kind == 'empty':                                                                           # looks without samples
        alive[len(a) // 4:len(a) // 4 + int(rng.integers(4, len(a) // 4))] = False
        whole = np.where(alive[:, None], whole, np.nan)
    stored = np.mod(270. - a, 360.) if declared else a.copy()
    order = np.argsort(stored, kind='stable')
    grid = RcsGrid(stored[order], [el], f / 1e9, ['VV'], rcs=whole[order][:, None, :, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz'),
                   extra=dict(imaging_coordinate_convention=VEHICLE_FRAME) if declared else {})
    rows = np.arange(len(a))
    label = (f'{kind} {number}: {len(a)} looks of {step:g} deg, {len(f)} up to {f[-1] / 1e9:g} GHz, el {el:g}, {"declared" if declared else "plain"} axes, {unit}, flips {flips.tolist()}, '
             f'mask at {reach / side:.2f} of the azimuth and {reach / ahead:.2f} of the frequency limit')
    x, y = corners.T
    across, along = np.abs(x * np.cos(ra) - y * np.sin(ra)), np.abs(x * np.sin(ra) + y * np.cos(ra))
    if min(np.abs(across / side - 1).min(), np.abs(along / ahead - 1).min()) < 1e-5:
        continue
    far = (across[alive] > side).any(), (along[alive] > ahead).any()
    near = ((across < side) & (along < ahead)).all(1) & alive
    try:
        image = source(grid, rows, f, el, unit, flips, 'composite')
    except ValueError as error:
        print('refused', label, str(error)[:120])
        continue
    drawn = corners * flips * scale
    text = masking.support_note(image, drawn)
    ends = [(u, v) for u in image.x[[0, -1]] for v in image.y[[0, -1]]]
    covers = Outline(drawn).contains_points(ends).all()
    wish = [f'The azimuth steps support only {float(f"{side * scale:.3g}"):g} {unit} to the side of the center.' if far[0] else '',
            f'The frequency steps support only {float(f"{ahead * scale:.3g}"):g} {unit} ahead of and behind the center.' if far[1] else '',
            '' if not any(far) else 'Part of the mask lies farther out at every azimuth, so Include reads too low.' if not near.any() else
            'Part of the mask lies farther out at some azimuths, where Include reads too low. Plot only the other azimuths to cut it right.']
    wish = '' if covers else ' '.join(each for each in wish if each)
    what = 'nothing' if not wish else ' + '.join(name for name, each in zip(('azimuth', 'frequency'), far) if each) + (', advice' if near.any() else ', nowhere right')
    seen[what] = seen.get(what, 0) + 1
    say(text == wish, f'{label}: "{text}" instead of "{wish}"')
    file = os.path.join(tempfile.gettempdir(), f'note_{seed}_{number}_{os.getpid()}.csv')
    save_mask(file, image, drawn, include=True)
    try:                                                                                          # ISAR of the same sweep: the same place, the same sentence
        plain = source(grid, rows, f, el, unit, flips, 'coherent')
        loaded, _definition = load_mask(file, plain)
        ends = [(u, v) for u in plain.x[[0, -1]] for v in plain.y[[0, -1]]]
        if not Outline(loaded).contains_points(ends).all() and not covers:
            say(masking.support_note(plain, loaded) == wish, f'{label}, on ISAR: "{masking.support_note(plain, loaded)}" instead of "{wish}"')
    except ValueError as error:
        print('no ISAR', label, str(error)[:100])
    os.remove(file)
    if not (any(far) and near.any()) or covers or advised >= cases // 3 or kind == 'missing':
        continue
    keep = near[order]                                                                            # the advice: plot only these azimuths
    turned = stored[order]
    for part in [each for whole_part in parts_of(keep) for each in np.split(whole_part, np.flatnonzero(np.diff(turned[whole_part]) > 2 * step) + 1)]:
        if len(part) * step < 24:                                                                 # too narrow to tell the target from its surroundings
            small.append(len(part) * step)
            continue
        advised += 1
        narrow = source(grid, part, f, el, unit, flips, 'composite')
        say(masking.support_note(narrow, drawn) == '', f'{label}: with the advised azimuths it still says "{masking.support_note(narrow, drawn)}"')
        (_, inner), _ = masking.comparison_cuts(narrow, drawn, name='cut')
        middle_rows, middle_cols = slice(len(part) // 4, -(len(part) // 4)), slice(len(f) // 4, -(len(f) // 4))
        level = lambda cut: 10 * np.log10(np.mean(np.abs(cut.rcs[middle_rows, 0, middle_cols, 0]) ** 2, axis=1))
        # the same mask and targets moved to the center, where every look supports them: what a cut with so few cells beside the target reads anyway
        moved = RcsGrid(turned, [el], f / 1e9, ['VV'], rcs=(whole * field(-target))[order][:, None, :, None], units=grid.units, extra=grid.extra)
        (_, central), _ = masking.comparison_cuts(source(moved, part, f, el, unit, flips, 'composite'), (corners - target) * flips * scale, name='cut')
        usual, off = level(central), level(inner)
        beyond_usual.append(float(np.abs(off).max() - np.abs(usual).max()))
        levels.append((round(float(off.min()), 2), round(float(off.max()), 2)))
        say(np.abs(off).max() < np.abs(usual).max() + .5, f'{label}: cut from the {len(part)} advised azimuths, Include reads {off.min():.2f} to {off.max():.2f} dB, and at the center {usual.min():.2f} to {usual.max():.2f} dB '
            f'(mask {2 * size:.2f} m wide, a cell is {C / (2 * f.mean() * np.radians(len(part) * step) * cos):.2f} x {C / (2 * (f[-1] - f[0]) * cos):.2f} m)')
print(f'     sentences {seen}; {advised} cuts of advised azimuths, levels {min((low for low, _ in levels), default=0)} to {max((high for _, high in levels), default=0)} dB, at most {max(beyond_usual, default=0):.2f} dB more off than the same cut at the center; {len(small)} parts too narrow for one')
print(f'=== {right} right, {wrong} wrong, {time.time() - started:.0f} s, notes seed {seed}', flush=True)
sys.exit(bool(wrong))
