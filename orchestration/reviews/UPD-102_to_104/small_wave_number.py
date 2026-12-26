"""GHOST's exact cylinders and spheres with materials of a very small wave number, against my own calculation with 60 digits
(the functions of UPD-094/other_series.py). small_wave_number.py [SECONDS] [SEED]

Counts values that are wrong by more than 1e-9 of the amplitude, and bodies that are refused, with the thickness of their thinnest layer.
"""
import os, sys, time, pathlib
seconds, seed = float(sys.argv[1]) if len(sys.argv) > 1 else 50., int(sys.argv[2]) if len(sys.argv) > 2 else 1
source = (pathlib.Path(__file__).resolve().parent.parent/'UPD-094'/'other_series.py').read_text().split('\nbox = {}')[0]; sys.argv = ['x', '1', str(seed)]
exec(source)
start, rows, refused = time.time(), [], []


def thin():
    """A medium in which the waves hardly turn: eps and mu far below 1, some with loss."""
    size, loss = 10**rng.uniform(-5, 0), rng.choice([0., 0., .1, 1.])
    e = complex(size, -loss*size); m = complex(rng.choice([1., 1., 10**rng.uniform(-2, .5)]))
    return (e, m) if rng.random() < .8 else (m, e)


number = 0
while time.time()-start < seconds:
    number += 1; outer = 10**rng.uniform(-1.5, .15)*.3                  # 1 cm to 0.4 m: up to 14 wavelengths in radius
    if rng.random() < .15: outer = rng.uniform(.6, 1.2)                 # up to 40 wavelengths
    count = int(rng.integers(0, 4)); cuts = np.sort(outer*rng.uniform(.05, 1., count)); radii = [*cuts, outer]
    if rng.random() < .3 and count: radii[-2] = outer*(1-10**rng.uniform(-4, -1.3))      # a thin outer layer
    radii = sorted(radii); media = [thin() if rng.random() < .7 else material() for _ in radii]
    kind = str(rng.choice(['solid', 'metal'])) if count else 'solid'
    core = (radii[0], *media[0]) if kind == 'solid' else (radii[0],); layers = [(r, *m) for r, m in zip(radii[1:], media[1:])]
    mp.mp.dps = digits(core, layers); top = highest(core, layers); n = np.arange(top)
    for pol in ('TM', 'TE'):
        a = coefficients(core, layers, pol == 'TM', n); mine = complex(-4j*mp.fsum(c*(-1)**int(k)*(2 if k else 1) for k, c in zip(n, a)))
        try: theirs = cylinder.layered_cylinder_amplitude(core, layers, F, pol)
        except ValueError as e: refused.append(('cylinder', kind, count, round(min(np.diff(radii)/np.array(radii[1:])), 5) if count else None, str(e)[:60])); continue
        rows.append(('cylinder', abs(theirs-mine)/abs(mine), core, layers, pol))
    if kind == 'solid' and not layers:
        n = np.arange(1, top); tm, te = (coefficients(core, [], way, n, .5) for way in (True, False))
        mine = float((2*np.pi/K0)**2/(4*np.pi)*abs(mp.fsum((-1)**int(k)*(2*int(k)+1)*(x-y) for k, x, y in zip(n, tm, te)))**2)
        try: rows.append(('sphere', abs(sphere.sigma_dielectric_sphere(*core, F)/mine-1), core, layers, ''))
        except ValueError as e: refused.append(('sphere', kind, 0, None, str(e)[:60]))
bad = [r for r in rows if not r[1] < 1e-9]
print(f'{number} bodies: {len(rows)} values ({sum(r[0] == "sphere" for r in rows)} of spheres), {len(bad)} off by more than 1e-9, largest {max(r[1] for r in rows):.1e}; {len(refused)} refused')
for r in sorted(bad, key=lambda r: -r[1])[:6]: print('   off by', f'{r[1]:.2e}', *r[2:])
print('refused, thinnest layer as a part of its radius:', sorted((r[3] for r in refused if r[3] is not None), reverse=True)[:12], {r[4] for r in refused})
