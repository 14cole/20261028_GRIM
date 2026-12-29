"""Do two versions of GRIM divide the same sweeps into the same sectors?  usage: same_sectors.py OLD NEW SEED COUNT

Random sweeps on the axes 0..360 and -180..180: one to three sectors with one or two step sizes, whole circles (also with both ends stored, with a finer part,
with a second pass), sweeps longer than a turn, single looks beside a sector and at the seam. Prints every kind of difference with its first examples.
"""
import json, subprocess, sys
import numpy as np
if sys.argv[1] == 'one':
    sys.path.insert(0, sys.argv[2]); from GRIM_Backend.isar.geometry import aperture_bands, angular_sublooks
    out = []
    for _, _, az in json.load(open(sys.argv[3])):
        az = np.array(az); all_ = list(range(len(az)))
        try: bands, centers = aperture_bands(all_, az); a = [[[int(i) for i in b] for b in bands], [None if c is None else round(float(c), 6) for c in centers]]
        except Exception as e: a = ['ERROR '+type(e).__name__+' '+str(e)[:80], None]
        s = []                                                      # the looks of Composite, called as plotting/modes/isar_mode.py does
        try:
            for band, center in zip(bands, centers) if a[1] is not None else ():
                values = az[band] if center is None else center+(az[band]-center+180.) % 360.-180.
                order = np.argsort(values); index = [band[i] for i in order]; physical = az.copy(); physical[index] = values[order]
                s += sorted([int(i) for i in each] for each in angular_sublooks(index, physical, maximum_span=20.))
        except Exception as e: s = 'ERROR '+type(e).__name__+' '+str(e)[:80]
        s = s if isinstance(s, str) else sorted(s)
        out.append([a, s])
    json.dump(out, open(sys.argv[4], 'w')); sys.exit()
rng = np.random.default_rng(int(sys.argv[3])); cases = []; pick = lambda *x: x[rng.integers(len(x))]
for _ in range(int(sys.argv[4])):
    low = pick(0., -180.); kind = pick('sector', 'sector at seam', 'two sectors', 'three sectors', 'circle', 'circle, both ends', 'circle, finer part', 'circle, second pass', 'over a turn', 'sector and a single look', 'two step sizes'); step = pick(.1, .25, .5, 1., 2., 5.); turn = np.arange(0, 360, step)
    sector = lambda start, span: start+np.arange(0, span+1e-9, step)
    if kind == 'sector': az = sector(rng.uniform(5, 200), rng.uniform(3*step, 100))
    elif kind == 'sector at seam': az = sector(np.round(rng.uniform(300, 355)/step)*step, rng.uniform(60, 120)) % 360
    elif kind == 'two sectors': az = np.r_[sector(rng.uniform(5, 60), rng.uniform(3*step, 60)), sector(rng.uniform(180, 260), rng.uniform(3*step, 60))]
    elif kind == 'three sectors': az = np.r_[sector(0., rng.uniform(3*step, 60)), sector(120, rng.uniform(3*step, 60)), 360-step-sector(0., rng.uniform(3*step, 60))[::-1]]
    elif kind == 'circle': az = turn+rng.uniform(0, step)*pick(0, 1)
    elif kind == 'circle, both ends': az = np.r_[turn, 360.]
    elif kind == 'circle, finer part': a = rng.integers(20, 200); az = np.unique(np.round(np.r_[turn, a+np.arange(0, 60, step/pick(2, 5, 10))], 6))
    elif kind == 'circle, second pass': az = np.sort(np.r_[turn, (turn+step*pick(.1, .3, .5)) % 360])
    elif kind == 'over a turn': az = np.arange(0, 360+rng.uniform(5, 200), step)
    elif kind == 'sector and a single look': az = np.r_[sector(rng.uniform(30, 90), rng.uniform(3*step, 100)), pick(0., 300., 359.5)]
    else: a = rng.uniform(20, 100); az = np.r_[sector(a, 40.), a+40.+np.arange(1, 200)*step/pick(5, 10)*1.]
    if kind != 'over a turn': az = az if low == 0. or kind == 'circle, both ends' else (az+180) % 360-180
    cases.append([kind, low, np.unique(np.round(az-(180. if low and kind in ('circle, both ends', 'over a turn') else 0.), 9)).tolist()])
json.dump(cases, open('sweeps.json', 'w'))
for tree, name in zip(sys.argv[1:3], ('old.json', 'new.json')): subprocess.run([sys.executable, '-W', 'ignore', __file__, 'one', tree, 'sweeps.json', name], check=True)
old, new = json.load(open('old.json')), json.load(open('new.json')); told = {}
for (kind, low, az), a, b in zip(cases, old, new):
    key = lambda x: sorted((tuple(sorted(s)) for s in x[0][0])) if x[0][1] is not None else x[0][0]
    for what, same in (('sectors', key(a) == key(b)), ('centers', a[0][1] == b[0][1] or key(a) != key(b)), ('Composite looks', a[1] == b[1])):
        if not same: told.setdefault((kind, what), []).append((low, az[0], az[-1], len(az), [len(s) for s in a[0][0]] if a[0][1] is not None else a[0][0], a[0][1], [len(s) for s in b[0][0]] if b[0][1] is not None else b[0][0], b[0][1], len(a[1]), len(b[1])))
print(len(cases), 'sweeps,', {k: sum(c[0] == k for c in cases) for k in sorted({c[0] for c in cases})})
for k, v in told.items(): print(f'{k}: {len(v)} differ, for example'); [print('   ', str(x)[:230]) for x in v[:2]]
if not told: print('no difference')
