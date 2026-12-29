"""exp(+jwt) minus the same target from a file that declares exp(-jwt) only in phase_reference: warnings, size of the difference; the same pair in Range Cal and ISAR."""
import warnings, numpy as np
from kit import *
az = np.arange(-3, 3.01, .25); f = np.arange(9, 11.001, .05); S = field([(0.3, 1., 0.)], az, f)
a = grid(az, 0., f, S, extra=dict(time_convention='exp(+jwt)', phase_reference='origin')); b = grid(az, 0., f, np.conj(S), extra=dict(phase_reference='origin, exp(-jwt)'))
from GRIM_Backend.datasets.phase_conventions import declared_time_sign
print('ISAR reads', declared_time_sign(a), declared_time_sign(b))
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always'); r = a.coherent_subtract(b)
print('largest difference of two identical targets: %.1f dBsm (target 0 dBsm)' % (20*np.log10(np.abs(np.asarray(r.rcs)).max())), '| warnings:', [str(x.message)[:300] for x in w])
print('result declares', {k: str(v)[:80] for k, v in r.extra.items() if k in ('time_convention', 'phase_reference')})
