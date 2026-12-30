"""f1_regular_missing.py: exact sweeps in which single looks or frequencies are missing at regular distances. Level of one target, its false returns, and what the plot says."""
import numpy as np
from rv import *
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest
from GRIM_Backend.plotting.modes.az_vs_range_mode import prepare_azimuth_range


def one(name, a, f, share, **options):
    sa, sf = np.diff(a).min(), np.diff(f).min(); across, along = C0 / (4e9 * f[-1] * np.deg2rad(sa)), C0 / (4e9 * sf)
    for part in share:
        at = (part[0] * across, part[1] * along); b, = isar(grid(a, f, field(a, f * 1e9, [(*at, 1.)])), **options)
        span = min(np.ptp(a), 10.) if b.get('composite') else np.ptp(a); cell = max(C0 / (2e9 * np.ptp(f)), C0 / (2e9 * f.mean() * np.deg2rad(min(span, 60)))); m = shown(b)
        print(f"{tree()} {name}: target at ({at[0]:.2f}, {at[1]:.2f}) m of ({across:.2f}, {along:.2f}): level {level_at(b, at, 1.5 * cell, m)[0]:.2f} dB, strongest false return {false_return(b, [at], (3.2 * cell,) * 2, m)[0]:.1f} dB; {b['isar_metadata_notes']}", flush=True)


f = np.round(np.arange(9., 11.001, .05), 3)
circle = np.arange(0., 360., 1.); one('full circle, 1 deg, multiples of 45 deg missing, Composite', circle[circle % 45 != 0], f, [(.5, 0), (0, .3)], composite_side=128)
sector = np.arange(-30., 30.01, .5); one('sector +-30 deg, 0.5 deg, multiples of 5 deg missing, coherent', sector[np.round(sector * 2) % 10 != 0], f, [(.3, 0), (.6, 0), (.85, 0)], aperture_mode='coherent')
one('the same as Composite', sector[np.round(sector * 2) % 10 != 0], f, [(.3, 0), (.6, 0), (.85, 0)], aperture_mode='composite', composite_side=128)
f = np.round(np.arange(8., 12.001, .01), 3); f = f[np.round(f * 100) % 10 != 0]; a = np.arange(-5., 5.01, .5)
one('8 to 12 GHz in 10 MHz steps without the multiples of 100 MHz', a, f, [(0, .2), (0, .5), (0, .8)], aperture_mode='coherent')
limit = C0 / (4e9 * .01)
for part in (.2, .5, .8):
    z = field(np.zeros(3), f * 1e9, [(0, part * limit, 1.)]); g = grid(np.arange(3.), f, z)
    p = prepare_azimuth_range(PlotRequest('az_vs_range', g, (PlotPlan('a', g, (range(3), [0], range(len(f)), [0])),), options=dict(window='Hanning', unit_name='m', unit_scale=1.))).items[0]
    x, d = np.asarray(p['range_axis']), np.asarray(p['display'])[0]; near = abs(x - part * limit) < .15
    print(f"{tree()} the same in Azimuth vs. Downrange, target at {part * limit:.2f} m: level {d[near].max():.2f} dB at {x[near][d[near].argmax()]:.3f} m, strongest false return {np.nanmax(d[~near]):.1f} dB; {p['metadata_notes']}")
