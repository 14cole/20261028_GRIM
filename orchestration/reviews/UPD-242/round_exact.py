"""Round cylinders drawn with many sides, Automatic against their exact series (my own, see ghost_kit.py): round_exact.py CHECKOUT [SIDES]
The drawn polygon has the area of the circle. Metal, impedance, dielectric, magnetic and coated, 0.03 to 0.8 wavelengths wide."""
import os, sys, warnings; warnings.simplefilter('ignore'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [sys.argv[1]+'/tools/GHOST', here+'/../../cross_review/results/second_round/scripts']
from ghost_kit import auto, circle, layered, snapshot
sides = int(sys.argv[2]) if len(sys.argv) > 2 else 120; ghz = 3.; lam = .299792458/ghz; grow = np.sqrt(2*np.pi/sides/np.sin(2*np.pi/sides)); looks = [0., 40., 100.]; worst = 0.
for wide in (.03, .1, .3, .8):
    r = wide*lam/2; ring = lambda q: circle(q*grow, sides)
    for name, parts, z, mats, radii, media, core in (('metal', [('2 0 0 0 0', ring(r), 1)], '', '', [r], [], 'pec'), ('50+30j ohm', [('2 0 1 0 0', ring(r), 1)], '1 constant 50 30 0 0', '', [r], [], ('z', 50+30j)),
            ('dielectric 4-0.4j', [('3 0 0 1 0', ring(r), 1)], '', '1 4 -0.4 1 0', [r], [], (4-.4j, 1.)), ('magnetic 3, 2-0.5j', [('3 0 0 1 0', ring(r), 1)], '', '1 3 0 2 -0.5', [r], [], (3., 2-.5j)),
            ('coated metal', [('3 0 0 1 0', ring(r), 1), ('4 0 0 1 0', ring(.8*r), 1)], '', '1 5 -1 1.5 -0.3', [.8*r, r], [(5-1j, 1.5-.3j)], 'pec')):
        try: got = auto(snapshot(parts, z, mats), ghz, looks)
        except Exception as exc: print(f'{wide} wavelengths {name}: {type(exc).__name__}: {str(exc)[:120]}'); continue
        e = [np.abs(got[p]-(s := layered(radii, media, core, ghz, p, np.zeros(1))[0])).max()/abs(s) for p in ('VV', 'HH')]; worst = max(worst, *e); print(f"{wide} wavelengths, {name}: VV {100*e[0]:.3f}%, HH {100*e[1]:.3f}% off, {got['meta'].get('polynomial_degree', 1)}: {got['meta']['panel_count']} panels", flush=True)
print(f'=== {sides} sides: at most {100*worst:.3f}% off')
