"""UPD-123, second commit: lines on the flat triangles of a round body, against the exact field with the outward direction of the true round shape.

    PYTHONPATH=orchestration/checks python round_lines.py CHECKOUT OUT

A line along a tube beside the middle of a flat strip, a ring halfway around it, and a slanted line; on a fine, a usual and a coarse mesh.
"""
import sys
import time
from pathlib import Path

probe = Path(__file__).resolve().parents[2] / 'checks' / 'probes' / 'probe_assembly.py'
source = probe.read_text(encoding='utf-8')
exec(compile(source[:source.index("with p.step('write the parts')")], str(probe), 'exec'))
exec(compile(source[source.index('# --- the Assembly tab'):source.index("with p.step('a vehicle built in the tab')")], str(probe), 'exec'))
began = time.time()
az, el = np.arange(2., 360., 8.), np.array([-20., 3., 10., 35.])
body_file('body.grim', az, el)
seam_file('seam.grim')
BODY = field('body.grim')
R = .12


def flat(turn, sides):
    """The radius of the mesh, whose strips are flat, in the direction `turn` (from +z toward +x)."""
    half = np.pi / sides
    return R * np.cos(half) / np.cos((turn % (2 * half)) - half)


def path(turn, y, sides):
    return np.stack([np.sin(turn) * flat(turn, sides), np.broadcast_to(y, np.shape(turn)), np.cos(turn) * flat(turn, sides)], -1)


def wanted(points, round_off=True, sides=48):
    """Straight pieces along the mesh, each with the direction of the round tube in its middle (or that of its flat strip)."""
    view = looks(az, el)
    total = 0
    for a, b in zip(points[:-1], points[1:]):
        turn = np.arctan2(*((a + b)[[0, 2]]))
        if not round_off:
            turn = (np.floor(turn / (2 * np.pi / sides)) + .5) * 2 * np.pi / sides
        along = unit(b - a)
        out = np.array([np.sin(turn), 0, np.cos(turn)])
        out = unit(out - (out @ along) * along)
        total = total + np.stack([seam_truth(view, f, a, b, out, fade_deg=0.) for f in GHZ], 2)
    return total


for sides in (96, 48, 24):
    write_stl(f'tube{sides}.stl', tube_body(R, .5, sides))
    step = 2 * np.pi / sides
    lines = {'along the tube': (np.array([1.5 * step + .9 * step / 2] * 2), np.array([-.3, .35]), 1),
             'halfway around': (np.radians(np.linspace(-90, 90, 181)) + .013, .1, 10),
             'slanted': (np.linspace(-.6, 1.4, 161), np.linspace(-.3, .3, 161), 8)}
    for name, (turn, y, every) in lines.items():
        with p.step(f'{sides} {name}'):
            fine = path(turn, y, sides)
            start_vehicle(f'tube{sides}.stl')
            part = f'gap{sides}{len(turn)}{every}'                         # names of their own, as the probe records texts by name
            add_line(part, 'gap', fine[::every], 'seam.grim')
            if not panel.build_button.isEnabled() or not panel.vehicle_parts()[1:]:
                print(f'{sides} around, {name}: can not be built: {panel.next_step_label.text()}')
                continue
            panel.shadow.setChecked(False)
            settle()
            found = build(f'line{sides}{len(turn)}{every}.grim') - BODY
            if len(turn) == 2:
                fine = path(np.full(2, turn[0]), np.array(y), sides)
            good, before = wanted(fine), wanted(fine, False, sides)
            peak = np.abs(good).max()
            print(f'{sides} around, {name}: {[each.placed for each in panel.vehicle_parts()[1:]]}; off by {np.abs(found - good).max() / peak:.1%} of the peak at most, {np.sqrt(np.mean(np.abs(found - good) ** 2)) / peak:.2%} on average '
                  f'(from the flat strips {np.abs(found - before).max() / peak:.1%}, {np.sqrt(np.mean(np.abs(found - before) ** 2)) / peak:.2%}); the two truths differ by {np.abs(good - before).max() / peak:.1%}', flush=True)

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
print('all in', round(time.time() - began, 1), 's')
sys.stdout.flush()
from probe_kit import leave
leave(0)
