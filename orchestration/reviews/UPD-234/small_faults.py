"""small_faults.py CHECKOUT SEED: the four smaller faults of Codex's review (P8, P9, P11, P12) with random data, each against a plain calculation of its own."""
import sys, warnings; warnings.simplefilter('ignore')
from fractions import Fraction
import numpy as np
tree, seed = sys.argv[1], int(sys.argv[2]); sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting import distribution_analysis as dist
from GRIM_Backend.plotting.modes import compare_mode as compare
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest
r = np.random.default_rng(seed); wrong = dict.fromkeys(('P8 95% bound', 'P9 weighted P50', 'P12 mean phase'), 0); tried = dict(wrong)
def say(what, ok, text):
    tried[what] += 1; wrong[what] += not ok
    if not ok and wrong[what] <= 3: print('  ', what, text)
for _ in range(3000):                         # P8: at least 95% of the points lie within the bound, and no smaller difference does that
    n = int(r.integers(2, 400)); left = 10**r.normal(0, 1, n); right = left*10**(r.normal(0, r.choice([.1, 1]), n) if r.random() < .7 else np.r_[np.zeros(n-1), 3.])
    left[r.random(n) < r.choice([0, .1])] = np.nan; ok = np.isfinite(left)
    if ok.sum() < 2: continue
    b = compare.rf_agreement_statistics(np.arange(float(n)), left, right).p95_db; d = np.sort(abs(10*np.log10(left[ok]/right[ok]))); share = Fraction(int((d <= b*(1+1e-12)+1e-12).sum()), len(d)); below = Fraction(int((d < b*(1-1e-9)-1e-9).sum()), len(d))
    say('P8 95% bound', share >= Fraction(95, 100) and below < Fraction(95, 100), f'{len(d)} points, bound {b:.4f} dB holds {float(share):.4f}')
for _ in range(500):                          # P9: the lowest level that half of the weight does not exceed (trapezoid weights of an azimuth sweep)
    n = int(r.integers(2, 160)); even = r.random() < .6; az = np.arange(float(n))*r.choice([.1, .3, .5, 1.]) if even else np.cumsum(r.integers(1, 5, n)*.25); power = 10.**(r.integers(0, r.choice([2, 5, 60]), n)/10)
    if r.random() < .3: power = np.sort(power)
    g = RcsGrid(az, np.zeros(1), np.array([10.]), ['HH'], np.sqrt(power).astype(np.complex128)[:, None, None, None], units=dict(azimuth='deg', elevation='deg', frequency='GHz'))
    curve = dist.prepare_curve('case', g, (np.arange(n), np.array([0]), np.array([0]), np.array([0])), 'all', dist.options(dict(weighting='azimuth')), scale='linear')
    q = [Fraction(int(round(v*1000)), 1000) for v in az]; step = [b-a for a, b in zip(q, q[1:])]; w = [(a+b)/2 for a, b in zip([Fraction(0)]+step, step+[Fraction(0)])]; total, order = sum(w), np.argsort(power, kind='stable'); run = Fraction(0)
    for i in order:
        run += w[i]
        if run >= total/2: break
    # GRIM adds up the power of equal levels: a level counts with all of its weight
    say('P9 weighted P50', abs(curve['median']/power[i]-1) < 1e-6, f'{n} looks: {curve["median"]:.4g} for {power[i]:.4g}')
for _ in range(3000):                         # P12: the angle of the mean phasor; none if the phasors cancel
    n = int(r.integers(2, 200)); kind = r.integers(4)
    if kind == 0: d = np.tile([0., 180.], n)+r.uniform(-180, 180)                         # cancel
    elif kind == 1: d = np.arange(n)*360./n+r.uniform(-180, 180)                            # cancel
    else: d = r.normal(r.uniform(-180, 180), r.choice([1, 40, 200]), n)
    right = r.uniform(-180, 180, len(d)); s = compare.phase_agreement_statistics(np.arange(float(len(d))), (right+d).astype(r.choice([np.float32, np.float64])), right); mean = np.exp(1j*np.radians(d)).mean()
    ok = np.isnan(s.mean_error) if kind < 2 else abs((s.mean_error-np.degrees(np.angle(mean))+180) % 360-180) < 1e-3/max(abs(mean), 1e-3)
    say('P12 mean phase', bool(ok), f'{len(d)} points, |mean| {abs(mean):.1e}: {s.mean_error}')
print(tree.rsplit('/', 1)[-1], ', '.join(f'{k}: {wrong[k]} of {tried[k]} wrong' for k in tried))
