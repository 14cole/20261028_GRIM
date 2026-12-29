"""The warning for uneven azimuths: is what it says true, does it miss or invent something?"""
import sys, re, numpy as np
from kit import *
from GRIM_Backend.reports.statistics import uneven_azimuth_warnings, azimuth_coverage_warnings
f = np.array([10.])
def warn(az, **kw):
    d = grid(np.sort(az), 0., f, np.ones((len(az), 1), complex), units=kw.pop('units', None))
    return uneven_azimuth_warnings([('a', d)], **kw)
def show(name, az, **kw):
    w = warn(az, **kw); print('%-52s n=%4d %s' % (name, len(az), w[0][:170] if w else '-'))
nose = lambda half, fine, coarse: np.unique(np.round(np.r_[np.arange(-180, 180, coarse), np.arange(-half, half + 1e-9, fine)], 6))
show('nose +-30 at 0.1, rest 1', nose(30, .1, 1.)); show('nose +-5 at 0.1, rest 1', nose(5, .1, 1.)); show('nose +-1 at 0.1 rest 1', nose(1, .1, 1.)); show('nose +-.4 at 0.1 rest 1', nose(.4, .1, 1.))
show('0-360 the same nose', np.sort(np.mod(nose(30, .1, 1.), 360.))); show('0-360 closed', np.r_[np.sort(np.mod(nose(30, .1, 1.), 360.)), 360.])
show('even circle', np.arange(0, 360, 1.)); show('even circle closed', np.arange(0, 361, 1.)); show('even -180..180', np.arange(-180, 181, 1.))
show('sector even', np.arange(-40, 41, .5)); show('two sectors same step', np.r_[np.arange(0, 21, 1.), np.arange(100, 121, 1.)]); show('two sectors other steps', np.r_[np.arange(0, 21, .25), np.arange(100, 121, 1.)])
show('nose and tail finer', np.unique(np.r_[np.arange(0, 360, 1.), np.mod(np.arange(-20, 20.01, .2), 360).round(6), np.arange(160, 200.01, .2).round(6)]))
alt = np.unique(np.round(np.concatenate([np.arange(k*10, k*10 + 10, .25 if k % 2 else 1.) for k in range(36)]), 6)); show('every other 10 deg 4x finer', alt)
show('... by 30-deg sectors', alt, sector_width_deg=30.); show('sector 0-10', alt, sector_width_deg=10.)
show('steps grow slowly 0.5 to 1.5', np.cumsum(np.linspace(.5, 1.5, 300))); show('rounded 1/3', np.round(np.arange(1080)/3, 1)); show('one missing look', np.delete(np.arange(0, 360, 1.), 50)); show('jitter 30%', np.arange(0, 360, 1.) + np.random.default_rng(1).uniform(-.3, .3, 360))
show('radians nose', np.radians(nose(30, .1, 1.)), units=dict(azimuth='rad'))
show('few looks 0 1 2 3 10 20 30', np.array([0, 1, 2, 3, 10, 20, 30.])); show('three looks', np.array([0, 1, 10.])); show('two looks', np.array([0, 10.]))
# truth of the numbers
rng = np.random.default_rng(2); bad = []
for t in range(1500):
    k = rng.integers(2, 6); edges = np.sort(rng.choice(np.arange(-180, 181, 5), k + 1, replace=False)); parts = [np.arange(a, b, rng.choice([.1, .25, .5, 1, 2])) for a, b in zip(edges[:-1], edges[1:])]
    az = np.unique(np.round(np.concatenate(parts), 6)); w = warn(az)
    if not w: 
        continue
    m = re.search(r': (\d+)% of the samples lie between (\S+) and (\S+) deg, which is (\d+)% of', w[0]); s, a, b, g = int(m[1]), float(m[2]), float(m[3]), int(m[4])
    inside = ((az >= a) & (az <= b)) if a <= b else ((az >= a) | (az <= b)); st = np.diff(az); cover = st[st <= 2.01].sum() if len(st) else 1; span = (b - a) if a <= b else (b + 360 - a)
    if abs(100*inside.mean() - s) > 1.01 or abs(100*span/cover - g) > 4: bad.append((abs(100*inside.mean() - s), 100*inside.mean(), s, 100*span/cover, g, edges.tolist(), [round(np.diff(p)[0], 2) if len(p) > 1 else 0 for p in parts], a, b))
print('statements checked, wrong:', len(bad)); [print(b) for b in sorted(bad, reverse=True)[:5]]
