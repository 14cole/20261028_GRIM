"""Two files with the same or opposite time convention in different spellings/fields: coherent add/subtract, I/Q compare, phase slope sign."""
import warnings, numpy as np; warnings.simplefilter('ignore')
from kit import *
from GRIM_Backend.plotting.modes.isar_mode import form_isar
az = np.arange(-3, 3.01, .25); f = np.arange(9, 11.001, .05); S = field([(0.3, 1., 0.)], az, f); T = field([(-.4, .5, -3.)], az, f)
def g(x, **e): return grid(az, 0., f, x, extra=e)
ops = [n for n in dir(g(S)) if 'coherent' in n or n in ('add', 'subtract')]
print('operations', ops)
def attempt(name, a, b):
    for op in ('coherent_subtract', 'coherent_add'):
        fn = getattr(a, op, None)
        if fn is None: continue
        try: r = fn(b); out = 'runs, result declares %r' % str(r.extra.get('time_convention', r.units.get('time_convention', '')))
        except Exception as x: out = 'REFUSED ' + str(x)[:160]
        print('%-62s %-18s %s' % (name, op, out))
attempt('exp(-jwt) with exp(−jwt) [same meaning, U+2212]', g(np.conj(S), time_convention='exp(-jwt)'), g(np.conj(T), time_convention='exp(−jwt)'))
attempt('exp(-jwt) with exp(-iwt) [same]', g(np.conj(S), time_convention='exp(-jwt)'), g(np.conj(T), time_convention='exp(-iwt)'))
attempt('exp(+jwt) with exp(-iwt) [opposite]', g(S, time_convention='exp(+jwt)'), g(np.conj(T), time_convention='exp(-iwt)'))
attempt('exp(+jwt) with e^{-jwt} [opposite]', g(S, time_convention='exp(+jwt)'), g(np.conj(T), time_convention='e^{-jwt}'))
attempt('exp(+jwt) with phase_reference exp(-jwt) only [opposite]', g(S, time_convention='exp(+jwt)'), g(np.conj(T), phase_reference='origin, exp(-jwt)'))
attempt('nothing with phase_reference exp(-jwt) only [opposite]', g(S), g(np.conj(T), phase_reference='origin, exp(-jwt)'))
attempt('exp(+jwt) with nothing', g(S, time_convention='exp(+jwt)'), g(T))
import GRIM_Backend.plotting.engineering_tools as E
print([n for n in dir(E) if 'cut' in n.lower()][:20])
