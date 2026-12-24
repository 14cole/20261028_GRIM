"""Compared files with their own azimuths, against the integral of a smooth pattern over the angles that the vehicle covers.

Vehicle and file: turn, sector, two sectors, one look, nose and tail, four looks; files with the same azimuths, finer ones,
own steps, and steps that jump at random. More than 0.65 dB counts as wrong. The argument is the seed.
"""
import sys, collections, numpy as np
from PySide6.QtWidgets import QApplication
app = QApplication([])
from GRIM_Backend.assembly import response_comparison as rc
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
db = lambda p: 10*np.log10(p)
page = rc.ResponseComparison()
def pattern():
    c, w, b = rng.uniform(0, 360, 3), rng.uniform(25, 60, 3), rng.uniform(1, 20, 3)
    return lambda a: .1 + sum(k*np.exp(-(((a - m + 180) % 360 - 180)/s)**2) for m, s, k in zip(c, w, b))
def vehicle(kind):
    """looks and the stretches they cover"""
    s = float(rng.choice([.5, 1, 2, 5]))
    if kind == 'turn': return np.arange(0, 360, s), [(0, 360)]
    if kind == 'sector': a, n = rng.integers(0, 360), int(rng.integers(20, 200)/s); return a + s*np.arange(n + 1), [(a, a + n*s)]
    if kind == 'two':
        a, b = rng.integers(0, 60), rng.integers(180, 220); n, m = int(60/s), int(80/s)
        return np.r_[a + s*np.arange(n + 1), b + s*np.arange(m + 1)], [(a, a + n*s), (b, b + m*s)]
    if kind == 'one': a = float(rng.integers(0, 360)); return np.array([a]), [(a, a)]
    if kind == 'nose and tail': return np.array([0., 180.]), [(0, 0), (180, 180)]
    if kind == 'four': return np.array([0., 90., 180., 270.]), None
def number(a):
    """the same looks, numbered another way; sometimes the closing look twice"""
    a = np.unique(np.round(a % 360, 6))
    m = rng.integers(3)
    if m == 1: a = np.sort((a + 180) % 360 - 180)
    if m == 2 and len(a) > 1 and a[0] == 0 and rng.random() < .7: a = np.append(a, 360.)
    if m == 1 and len(a) > 1 and a[0] == -180 and rng.random() < .7: a = np.append(a, 180.)
    return a
def file(built, kind):
    if kind == 'same': return built
    if kind == 'finer everywhere': return np.unique(np.round(np.r_[built % 360, np.arange(0, 360, .5)], 6))
    if kind == 'finer near the nose': return np.unique(np.round(np.r_[built % 360, np.arange(0, 360, 3), np.arange(0, 40, .25), np.arange(320, 360, .25)], 6))
    if kind == 'own steps': return np.round(np.arange(rng.uniform(0, .3), 360, float(rng.choice([.3, .7, 1.1, 1.7, 2.3]))), 6)
    if kind == 'own uneven': return np.unique(np.round(np.cumsum(rng.uniform(.3, 2.5, 400)) % 360, 6))
bad, count, worst = collections.defaultdict(list), collections.Counter(), collections.defaultdict(float)
for case in range(1200):
    vk = ['turn', 'sector', 'two', 'one', 'nose and tail', 'four'][case % 6]
    fk = ['same', 'finer everywhere', 'finer near the nose', 'own steps', 'own uneven'][(case//6) % 5]
    f, (built, parts) = pattern(), vehicle(vk); own = number(file(built, fk)); built = number(built)
    page._last_result = dict(axes=(built, 0, 0, 0), errors=[], curves=[(rc.WHOLE, 'W', built, db(f(built))), (('variant', 'v'), 'V', own, db(f(own)))])
    try: page._collect(True)
    except Exception as problem: bad[vk, fk].append((case, repr(problem))); count[vk, fk] += 1; continue
    got = [r['statistics'] and r['statistics']['average'] for r in page._rows if r['key'] in (rc.WHOLE, ('variant', 'v'))]
    count[vk, fk] += 1
    if parts is None or vk in ('one', 'nose and tail'):
        looks = {'one': built[:1] % 360, 'nose and tail': np.array([0., 180.]), 'four': np.array([0., 90., 180., 270.])}[vk]
        want = db(f(looks).mean()); has = np.isin(np.round(looks, 6), np.round(own % 360, 6)).all()
        if vk == 'four': want = [want, want if has else db(f(np.arange(0, 360, .01)).mean())]
        else: want = [want, want if has else None]
    else:
        fine = np.concatenate([np.arange(a, b, .01) for a, b in parts]); want = [db(f(fine).mean())]*2
    for name, g, t in zip(('vehicle', 'file'), got, want):
        if (g is None) != (t is None): bad[vk, fk].append((case, name, g, t)); continue
        if g is None: continue
        worst[vk, fk] = max(worst[vk, fk], abs(g - t))
        if abs(g - t) > .65: bad[vk, fk].append((case, name, round(g, 3), round(t, 3), len(built), len(own)))
print(sum(count.values()), 'cases; largest deviation in dB per kind of vehicle and file')
for k in count: print(f'  {k[0]:14s} {k[1]:20s} {count[k]:4d}  {worst[k]:.3f}  wrong {len(bad[k])}', *bad[k][:2])
