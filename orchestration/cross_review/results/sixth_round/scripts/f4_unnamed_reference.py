"""f4_unnamed_reference.py: is a coherent sum of opposite time conventions refused when the phase reference isn't known?

A target is measured (exp(+jwt)), calibrated with Range Cal, then a background that declares exp(-jwt) is
subtracted. Only the exact reference's phase_reference differs between the cases.
"""
import numpy as np
from rv import tree, C0
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import coherent_divide

az, f = np.arange(-10, 10.01, 0.5), np.arange(9, 11.001, 0.05)
def grid(field, **extra):
    return RcsGrid(az, [0.], f, ['VV'], np.asarray(field, complex)[:, None, :, None],
                   units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=extra)
k = 4 * np.pi * f * 1e9 / C0; a = np.deg2rad(az)[:, None]
point = lambda x, y, s=1.: s * np.exp(-1j * k * (x * np.sin(a) + y * np.cos(a)))
target, support = point(0., 0.4), point(0.3, -0.5)       # both 0 dBsm
one = np.ones((len(az), len(f)), complex)
db = lambda z: 20 * np.log10(np.abs(z))

def attempt(name, left, right, truth):
    try: out = left.coherent_subtract(right)
    except ValueError as e: print(f'{tree()} {name}: refused ({str(e)[:75]}...)'); return
    z = out.rcs[:, 0, :, 0]; print(f'{tree()} {name}: combined; error of the difference up to {np.abs(z - truth).max():.2f} (field), level {db(z).min():+.1f} to {db(z).max():+.1f} dBsm instead of {db(truth).min():+.1f} to {db(truth).max():+.1f}; notes {[key for key in out.extra][:6]}')

for reference in ('origin', None):
    exact = grid(one, **({'phase_reference': reference} if reference else {}))
    cal = grid((target + support) * 2).range_calibrate(grid(one * 2), exact, 0.)
    print('   phase_reference of the calibrated data:', cal.extra['phase_reference'][:110])
    attempt(f'Range Cal, exact reference with phase_reference={reference!r}, minus exp(-jwt) support', cal, grid(np.conj(support), time_convention='exp(-jwt)'), target)
for text in ('origin, exp(-jwt)', 'arbitrary origin, exp(-jwt)', 'unspecified, exp(-jwt)', 'phase center unknown; exp(-iwt)'):
    attempt(f'exp(+jwt) minus support with phase_reference={text!r}', grid(target + support, time_convention='exp(+jwt)'), grid(np.conj(support), phase_reference=text), target)
