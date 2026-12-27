"""UPD-123, second commit: points on a round body with the directions of the round shape given, as in vehicles saved before; hidden by the body or not.

    PYTHONPATH=orchestration/checks python round_shadow.py CHECKOUT OUT          # works with both versions

No part of a round body hides a point that is on its lit side. Prints how much is missing, and how the two versions differ if the other wrote its result before.
"""
import sys
from pathlib import Path

probe = Path(__file__).resolve().parents[2] / 'checks' / 'probes' / 'probe_assembly.py'
source = probe.read_text(encoding='utf-8')
exec(compile(source[:source.index("with p.step('write the parts')")], str(probe), 'exec'))
exec(compile(source[source.index('# --- the Assembly tab'):source.index("with p.step('a vehicle built in the tab')")], str(probe), 'exec'))
az, el = np.arange(1., 360., 3.), np.array([-20., -5., 0., 10., 35.])
body_file('body.grim', az, el)
point_file('ball.grim', 'ball')
BODY, R = field('body.grim'), .12
rng = np.random.default_rng(12)
for sides in (24, 48, 96):
    with p.step(f'tube with {sides} strips'):
        write_stl('tube.stl', tube_body(R, .5, sides))
        turn, y = rng.uniform(0, 2 * np.pi, 10), rng.uniform(-.45, .45, 10)
        half = np.pi / sides
        r = R * np.cos(half) / np.cos((turn % (2 * half)) - half)
        out = np.column_stack([np.sin(turn), 0 * turn, np.cos(turn)])
        places = {f'p{i}': ('ball', tuple(at), tuple(normal), (0., 1., 0.)) for i, (at, normal) in enumerate(zip(out * r[:, None] + np.outer(y, (0, 1, 0)), out))}
        start_vehicle('tube.stl')
        panel.skin_angle_tol.setValue(10.) if hasattr(panel, 'skin_angle_tol') else None
        if COPIES_FROM_POINTS:
            add_copies(f'ball{sides}', 'ball.grim', copy_rows(places))
        else:
            write_points('points.csv', places)
            add_from_csv('point', 'points.csv')
            set_response('point', 'ball', 'ball.grim')
        view = looks(az, el)
        above = np.degrees(np.arcsin(np.stack([view[0] @ n for n in out], -1)))
        nearest = np.where(above > 0, above, 90.).min(-1)
        wanted = np.stack([point_truth(view, f, places.values()) for f in GHZ], 2)
        for hide in (False, True):
            panel.shadow.setChecked(hide); settle()
            found = build(f'tube{sides}{int(hide)}.grim') - BODY
            off = np.abs(found - wanted).max((-1, -2)) / np.abs(wanted).max()
            print(f"{sides} strips, {'the body hides' if hide else 'nothing hidden'}: off by {off.max():.1%} of the peak at most, wrong at {np.mean(off > 1e-3):.1%} of the looks; "
                  + ', '.join(f'{low} to {high} deg above the skin of a point {np.mean(off[(nearest >= low) & (nearest < high)] > 1e-3):.0%}' for low, high in ((0, 1), (1, 2), (2, 4), (4, 8), (8, 90))
                              if ((nearest >= low) & (nearest < high)).any()), flush=True)
            np.save(p.out / f'found{sides}{int(hide)}.npy', found)
for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'][:500], problem.get('trace', '')[-700:])
sys.stdout.flush()
from probe_kit import leave
leave(0)
