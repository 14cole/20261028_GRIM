"""The examples of the report, with exact values from ref.py (mpmath, 60 digits) or my own formula. Run with and without OLD=1."""
import sys, cmath
import numpy as np
import freddy_exact as ref
from freddy_rows_missed import rows_of, myz, ETA0
from freddy_rows_kit import worst_error
def show(name, st, fs, at):
    r = rows_of(fs, st); rf, rz = np.array(r.frequencies), np.array(r.impedance); z = complex(np.interp(at, rf, rz.real), np.interp(at, rf, rz.imag)); g = (z-ETA0)/(z+ETA0)
    exact = complex(ref.solve(at, 0., [('sheet', s[1]) if len(s) == 2 else (s[0], s[1], s[2]) for s in st], 'te')['metal'])
    print(f'{name}: at {at} GHz exact reflection {exact:.4f}, from the exported rows {g:.4f}, error {abs(abs(g-exact)):.4f}; FREDDY says largest error {r.after:.4f}, unresolved {r.unresolved}, rows added {r.added}')
p = [(16-.00016j, 1+0j, 1.8737028625e-3), (1.05-1.05e-5j, 1+0j, 7.314185e-3)]*4+[(1.05-1.05e-5j, 1+0j, 22.48443e-3)]; fs = np.linspace(2, 18, 17).tolist()
r = rows_of(fs, p); e, at = worst_error(r, p, 2, 18, 400001); show('mirror of 4 pairs over a cavity, 2-18 GHz step 1', p, fs, float(at))
c = [('sheet', 5.), (1.05-.001j, 1+0j, .0559979085465608)]; fs = np.linspace(2, 18, 5).tolist(); show('5 ohm sheet, 56 mm foam, 2-18 GHz step 4', c, fs, 2.612458)
from ibc.particle_shape import bruggeman, ParticleShape
z = [46.0069937397614, -99.00847979932348]; f = [0.6492120727755587, 0.35078792722444124]; s = [ParticleShape('flake', 52.5644), ParticleShape('flake', 15.1812)]
try: print('Bruggeman, lossless eps 46 and -99, flakes:', bruggeman([np.array([complex(v)]) for v in z], f, s))
except ValueError as x: print('Bruggeman, lossless eps 46 and -99, flakes:', x)
