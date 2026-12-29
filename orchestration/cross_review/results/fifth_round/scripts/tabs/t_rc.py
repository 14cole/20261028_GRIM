"""Range Cal with files that declare exp(-jwt) in several spellings and fields: refused, or which sign of the offset?"""
import warnings, numpy as np; warnings.simplefilter('ignore')
from kit import *
az = np.arange(-3, 3.01, .25); f = np.arange(9, 11.001, .05); c = .299792458
y0, dR = 1.0, .4
sigma = field([(0.3, y0, 0.)], az, f)            # DUT in exp(+jwt)
R = f[None, :]*0 + 1
sys_ = np.exp(1j*(.7 + 3*f))[None, :]*2.
cal = field([(0., 0., -10.)], az, f)              # exact standard at the reference
meas = cal*sys_*np.exp(-1j*4*np.pi*f*dR/c)[None, :]   # measured dR farther
dut = sigma*sys_
def grids(extra, conj):
    g = (np.conj if conj else np.asarray)
    return [grid(az, 0., f, g(x), extra=dict(extra)) for x in (dut, meas, cal)]
def show(name, extra, conj):
    d, m, e = grids(extra, conj)
    try: out = d.range_calibrate(m, e, dR)
    except Exception as x: print('%-58s REFUSED: %s' % (name, str(x)[:150])); return
    a = np.asarray(out.rcs)[:, 0, :, 0]; t = np.conj(sigma) if conj else sigma
    err = 20*np.log10(np.sqrt(np.mean(abs(a - t)**2)/np.mean(abs(t)**2)) + 1e-12)
    ph = np.unwrap(np.angle(a[12]*np.conj(t[12]))); slope = np.polyfit(f, ph, 1)[0]*c/(4*np.pi)
    print('%-58s runs; error %.1f dB, offset wrong by %.3f m; result says %r' % (name, err, slope, {k: str(v)[:40] for k, v in out.extra.items() if 'time_conv' in k}))
show('declared exp(+jwt), data +jwt', dict(time_convention='exp(+jwt)'), False)
show('nothing declared, data +jwt', dict(time_convention=''), False)
for s in ('exp(-jwt)', 'exp(-iwt)', 'exp(−jωt)', 'e^{-jwt}', 'e^(-jwt)', 'exp(-j2*pi*f*t)', 'physics', 'exp(-j\twt)'): show('data -jwt, time_convention=%r' % s, dict(time_convention=s), True)
show("data -jwt, only phase_reference='origin, exp(-jwt)'", dict(time_convention='', phase_reference='origin, exp(-jwt)'), True)
show("time +jwt but phase_reference says exp(-jwt)", dict(time_convention='exp(+jwt)', phase_reference='origin, exp(-jwt)'), False)
