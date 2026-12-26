"""Bodies like those of small_wave_number.py: which are refused? refused.py SEEDS BODIES"""
import os, sys, pathlib, numpy as np
seeds, bodies = int(sys.argv[1]), int(sys.argv[2])
root = pathlib.Path(__file__).resolve().parent.parent
source = (root/'UPD-094'/'other_series.py').read_text().split('\nbox = {}')[0]; sys.argv = ['x', '1', '1']
exec(source)
def thin():
    size, loss = 10**rng.uniform(-5, 0), rng.choice([0., 0., .1, 1.]); e = complex(size, -loss*size); m = complex(rng.choice([1., 1., 10**rng.uniform(-2, .5)]))
    return (e, m) if rng.random() < .8 else (m, e)
total, refused = 0, []
for seed in range(1, seeds+1):
    rng = np.random.default_rng(seed)
    for number in range(bodies):
        outer = 10**rng.uniform(-1.5, .15)*.3
        if rng.random() < .15: outer = rng.uniform(.6, 1.2)
        count = int(rng.integers(0, 4)); cuts = np.sort(outer*rng.uniform(.05, 1., count)); radii = [*cuts, outer]
        if rng.random() < .3 and count: radii[-2] = outer*(1-10**rng.uniform(-4, -1.3))
        radii = sorted(radii); media = [thin() if rng.random() < .7 else material() for _ in radii]
        kind = str(rng.choice(['solid', 'metal'])) if count else 'solid'
        core = (radii[0], *media[0]) if kind == 'solid' else (radii[0],); layers = [(r, *m) for r, m in zip(radii[1:], media[1:])]
        for pol in ('TM', 'TE'):
            total += 1
            try: cylinder.layered_cylinder_amplitude(core, layers, F, pol)
            except ValueError as e:
                r = np.array(radii); k = [abs(np.sqrt(complex(m[-2])*complex(m[-1]))) for m in (([core] if len(core) > 1 else []) + layers)]
                refused.append((round(float(min(np.diff(r)/r[1:])), 5) if count else None, pol, kind, (r*2*np.pi/.299792458*F).round(2).tolist() if F < 100 else (r*2*np.pi*F*1e9/299792458 if False else r).round(4).tolist(), ['%.1e' % x for x in k], str(e)[:90]))
print(f'{total} values, {len(refused)} refused')
for r in sorted(refused, key=lambda r: -(r[0] or 9))[:14]: print(r)
print('F', F)
