"""My repeat of finding F1 of the Codex review of FREDDY (comment 8177650452): rows are added between the requested ones only where one of seven points sees a miss."""
import sys
import numpy as np
from ibc.impedance_rows import refine_impedance_rows, ETA0
C = 299792458.
def coating(d, table):
    f0, e0 = np.array([r[0] for r in table]), np.array([r[1] for r in table], complex)
    def solve(f):
        f = np.asarray(f, float); e = np.interp(f, f0, e0.real) + 1j * np.interp(f, f0, e0.imag); n = np.sqrt(e); n = np.where(n.imag > 0, -n, n)
        return 1j * ETA0 / n * np.tan(2 * np.pi * f * 1e9 / C * n * d)
    return solve
gamma = lambda z: (z - ETA0) / (z + ETA0)
def look(name, d, table, requested):
    solve = coating(d, table); rows = refine_impedance_rows(requested, solve); f = np.linspace(requested[0], requested[-1], 400001); z = np.asarray(rows.impedance)
    line = np.interp(f, rows.frequencies, z.real) + 1j * np.interp(f, rows.frequencies, z.imag); off = np.abs(gamma(line) - gamma(solve(f))); i = int(off.argmax())
    level = 20 * np.log10(np.abs(gamma(line)) / np.abs(gamma(solve(f)))); j = int(np.abs(level).argmax())
    print(f'{name}: {len(rows.frequencies)} rows, FREDDY says at most {rows.after:.3g}; largest miss {off[i]:.3f} at {f[i]:.4f} GHz; largest level error {level[j]:+.1f} dB at {f[j]:.4f} GHz; {np.mean(np.abs(level) > 1):.1%} of the band more than 1 dB off')
look('narrow peak in the material file, 0.1 GHz wide, 2 GHz step', .005, [(8, 1), (8.05, 4 - 2j), (8.1, 1), (10, 1)], [8., 10.])
f = np.linspace(2, 18, 321); lorentz = lambda f0, w: [(x, 3 + 1.5 * f0 ** 2 / (f0 ** 2 - x ** 2 + 1j * w * x)) for x in f]
for w in (.05, .1, .2, .5, 1.):
    look(f'Lorentz peak at 9.3 GHz, width {w} GHz, file every 0.05 GHz, 1 GHz step', .002, lorentz(9.3, w), list(np.arange(2., 18.1, 1.)))
look('the same peak 0.1 GHz wide, 0.25 GHz step', .002, lorentz(9.3, .1), list(np.arange(2., 18.1, .25)))
