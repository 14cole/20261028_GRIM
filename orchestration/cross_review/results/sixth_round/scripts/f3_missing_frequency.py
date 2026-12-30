"""f3_missing_frequency.py: Azimuth vs. Downrange of one 0 dB target when one to three single frequencies of an exact sweep are missing.

"plain sum" is my own: the Hanning-weighted sum over the samples that are there, each with half the distance between its neighbors.
"""
import sys
import numpy as np
from rv import *
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest
import GRIM_Backend.plotting.modes.az_vs_range_mode as M


def profile(f, y):
    z = field(np.zeros(3), f * 1e9, [(0, y, 1.)]); g = grid(np.arange(3.), f, z)
    p = M.prepare_azimuth_range(PlotRequest('az_vs_range', g, (PlotPlan('a', g, (range(3), [0], range(len(f)), [0])),), options=dict(window='Hanning', unit_name='m', unit_scale=1.))).items[0]
    return np.asarray(p['range_axis']), np.asarray(p['display'])[0], p['metadata_notes'], z[0]


def plain(f, z, x):
    w = (.5 - .5 * np.cos(2 * np.pi * (f - f[0]) / np.ptp(f))) * np.gradient(f)
    s = np.exp(4j * np.pi * 1e9 / C0 * np.outer(x, f)) @ (z * w); return 20 * np.log10(np.maximum(abs(s) / w.sum(), 1e-9))


def measure(x, d, y, cell):
    near = abs(x - y) < 2.2 * cell; far = np.where(near, np.nan, d); i = np.nanargmax(far); return np.nanmax(d[near]), far[i], x[i]


if len(sys.argv) < 2:
    for start, stop, step, missing in ((8, 12, .1, [17]), (8, 11, .1, [14]), (8, 12, .1, [11, 24]), (9, 10, .05, [8]), (8, 9.5, .1, [3, 7, 12]), (8, 10, .1, [5, 9, 14])):
        f = np.round(np.arange(start, stop + step / 2, step), 6); n = len(f); f = np.delete(f, missing); limit = C0 / (4e9 * step); cell = C0 / (2e9 * (stop - start))
        print(f'{tree()} {start} to {stop} GHz by {step * 1000:g} MHz, {len(missing)} of {n} missing ({", ".join(f"{start + q * step:g}" for q in missing)} GHz), range limit {limit:.3f} m' + ('; taken for scattered frequencies' if hasattr(M, '_evening') and M._evening(f * 1e9) is not None else ''))
        for part in (.3, .6, .8, .9):
            x, d, notes, z = profile(f, part * limit); a = measure(x, d, part * limit, cell); b = measure(x, plain(f, z, x), part * limit, cell)
            print(f'     target at {part * limit:.2f} m: level {a[0]:.1f} dB, strongest false return {a[1]:.1f} dB at {a[2]:.2f} m; plain sum {b[0]:.1f} and {b[1]:.1f} dB {notes or ""}')
else:
    r = np.random.default_rng(1)
    for low, high in ((9, 15), (16, 25), (26, 45), (46, 101)):
        rows = {p: [] for p in (.3, .6, .8, .9)}; used = 0
        for case in range(120):
            n = int(r.integers(low, high + 1)); f = np.round(8 + np.arange(n) * .05, 6); k = int(r.integers(1, 4)); f = np.delete(f, r.choice(np.arange(1, n - 1), k, replace=False)); limit = C0 / (4e9 * .05); cell = C0 / (2e9 * np.ptp(f))
            used += hasattr(M, '_evening') and M._evening(f * 1e9) is not None and np.ptp(np.diff(f)) > .04
            for p in rows: x, d, notes, z = profile(f, p * limit); a = measure(x, d, p * limit, cell); b = measure(x, plain(f, z, x), p * limit, cell); rows[p].append((a[0], a[1], b[0], b[1]))
        for p in rows:
            v = np.array(rows[p]); print(f'{tree()} {low} to {high} frequencies, 1 to 3 missing, target at {p} of the limit: level lowest/highest {v[:, 0].min():.1f}/{v[:, 0].max():.1f} dB; false returns 50/90/100 % {np.percentile(v[:, 1], [50, 90, 100]).round(1)} (plain sum {np.percentile(v[:, 3], [50, 90, 100]).round(1)}); taken for scattered {used} of 120')
