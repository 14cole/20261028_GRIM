"""A build with several frequencies against one build for each of them: does a frequency read the same?

usage: assembly_frequencies_random.py CHECKOUT OUT SEED SECONDS
Random flat decks and tubes with one to three low walls; a line and a 3-D part at up to four points, each with an even response;
looks from -0.3 to 20 degrees up and from anywhere around. On flat skin the two must agree; on a tube a small change at the
edge of a shadow is known (its shadow rays start at a height that the highest frequency limits).
"""
import sys, time
from collections import Counter
from assembly_lab import *
from GRIM_Backend.assembly.headless import Vehicle

rng = np.random.default_rng(int(sys.argv[3])); end = time.time() + float(sys.argv[4]); d = fresh('several')
known = np.array([1., 2., 3., 5., 8., 12.]); flat = lambda p, f=3: 0.4 + 0*p; line2d(d/'g.grim', known, flat, flat, 1.)
body(d/'part.grim', np.arange(0, 361, 10.), np.arange(-90, 91, 10.), known, .01)
el = np.array([-.3, -.2, 0., .1, .2, .24, .26, .5, 1., 2., 3., 5., 10., 20.]); count, wrong, largest, spent = Counter(), Counter(), Counter(), Counter()
while time.time() < end:
    kind = 'deck' if rng.random() < .5 else 'tube'; az = np.sort(rng.uniform(0, 360, 6)); some = np.sort(rng.choice(known, 3, replace=False))
    walls = []
    for _ in range(rng.integers(1, 4)):
        x, y = rng.uniform(-14, 10), rng.uniform(1, 5)*rng.choice([-1, 1]); walls.append((x, y, x+rng.uniform(.5, 6), y+rng.uniform(.2, 1.5), rng.uniform(.03, 1.2)))
    if kind == 'deck':
        skin, top = [box([-20, -10, -5], [20, 10, 0])], 0.; walls = [box([a, b, .001], [c, e, h]) for a, b, c, e, h in walls]; spots = lambda x: (x, rng.uniform(-.8, .8), 0.)
    else:
        top = rng.uniform(5, 9); sides = int(rng.choice([48, 72, 120, 180])); skin = [revolve([(-20, 0), (-20, top), (20, top), (20, 0)], sides)]
        walls = [box([a, b, top*.4], [c, e, np.sqrt(top**2-min(abs(b), abs(e))**2)+h]) for a, b, c, e, h in walls if max(abs(b), abs(e)) < .8*top]; spots = lambda x: (x, 0., top)
    stl(d/'m.stl', np.concatenate(skin+walls)); xs = np.sort(rng.uniform(-12, 12, 2)); xs[1] += 2.
    csv(d/'l.csv', [('a', [spots(xs[0]), spots(xs[1])])]); (d/'p.csv').write_text('x,y,z,roll_x,roll_y,roll_z\n'+''.join('%.6f,%.6f,%.6f,1,0,0\n' % spots(rng.uniform(-14, 14)) for _ in range(rng.integers(1, 5))))
    for what in ('line', '3-D part'):
        def built(frequencies):
            body(d/'b.grim', az, el, frequencies); v = Vehicle(d/'b.grim', d/'m.stl', units='inches')
            v.add_line(d/'g.grim', d/'l.csv') if what == 'line' else v.add_3d_part(d/'part.grim', d/'p.csv')
            begun = time.time(); v.build(d/'v.grim'); spent[len(frequencies)] += time.time()-begun; count['builds', len(frequencies)] += 1
            return field(d/'v_parts.grim')[4]
        together = built(some)
        for i, f in enumerate(some):
            alone = built([f])[:, :, 0]; both = together[:, :, i]; strong = np.maximum(np.abs(alone), np.abs(both)).max(axis=2); away = np.abs(both-alone).max(axis=2)
            for j, up in enumerate(el):
                case = (kind, what, 'edge-on' if abs(up) < .25 else 'above' if up > 0 else 'below'); share = away[:, j]/np.maximum(strong[:, j], 1e-7)       # 1e-7: -140 dBsm
                count[case] += len(az); wrong[case] += int((share > (1e-5 if kind == 'deck' else .05)).sum()); largest[case] = max(largest[case], float(away[:, j].max()))
for case in sorted(x for x in count if x[0] != 'builds'): print('%-5s %-9s %-8s %6d of %7d differ, by at most %6.1f dBsm' % (*case, wrong[case], count[case], db(max(largest[case], 1e-9))))
print('builds:', count['builds', 3], 'with three frequencies,', '%.3f s each;' % (spent[3]/max(count['builds', 3], 1)), '%.3f s with one' % (spent[1]/max(count['builds', 1], 1)))
