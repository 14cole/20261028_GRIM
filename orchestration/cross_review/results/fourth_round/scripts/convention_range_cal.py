"""convention_range_cal.py: Range Cal where all three files declare the other time convention, written with j and with i. Refused, or calibrated with the wrong sign?
A target at 0.5 m, a calibration sphere measured at 0.2 m whose exact level is 1, stated offset 0.2 m: right is the target at 0.5 m."""
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
f = np.arange(9., 11.01, .05); az = np.array([0.]); k = 4*np.pi*f*1e9/299792458.
def file(range_m, text):
    a = np.exp(-1j*k*range_m)[None, None, :, None]
    return RcsGrid(az, np.array([0.]), f, ['VV'], np.conj(a) if '-' in text else a, units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=dict(time_convention=text))
def place(samples, sign):
    r = np.arange(-1.5, 1.5, .001); return r[np.argmax(np.abs((samples[None]*np.exp(sign*1j*np.outer(r, k))).sum(1)))]
for text in ('exp(+jwt)', 'exp(+iwt)', 'exp(-jwt)', 'exp(-iwt)', '-iwt'):
    try:
        out = file(.5, text).range_calibrate(file(.2, text), file(0., text), .2, convention_attested=True)
        a = np.asarray(out.rcs)[0, 0, :, 0]; print(f'{text:10s} calibrated: target at {place(a, -1. if "-" in text else 1.):+.2f} m, in the convention the file declares')
    except Exception as e: print(f'{text:10s} {type(e).__name__}: {str(e)[:170]}')
