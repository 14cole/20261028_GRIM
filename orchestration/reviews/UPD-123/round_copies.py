"""UPD-123, second commit: copies at any place on the flat triangles of a round body, against the exact field with the direction of the true round shape.

    PYTHONPATH=orchestration/checks python round_copies.py CHECKOUT OUT

A tube and an ogive; many looks, so that some are just above the horizon of a point: there the flat triangle must not hide its own point.
"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
exact = (HERE / 'copies.py').read_text(encoding='utf-8')
__file__ = str(HERE / 'copies.py')
exec(compile(exact[:exact.index('began = time.time()')], __file__, 'exec'))
began = time.time()
solved('latch.grim')
az, el = np.arange(1., 360., 3.), np.array([-20., 0., 10., 35.])
body_file('body.grim', az, el)
BODY = field('body.grim')
rng = np.random.default_rng(8)


def on(tri, keep, count):
    area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    pick = tri[rng.choice(len(tri), 20 * count, p=area / area.sum())]
    s, t = np.sqrt(rng.random(len(pick))), rng.random(len(pick))
    points = (1 - s)[:, None] * pick[:, 0] + (s * (1 - t))[:, None] * pick[:, 1] + (s * t)[:, None] * pick[:, 2]
    return points[keep(points)][:count]


def body(outline, around):
    """A closed round body about y from (radius, y), its triangles facing out."""
    turn = np.linspace(0, 2 * np.pi, around + 1)
    ring = lambda r, y: np.stack([r * np.sin(turn), 0 * turn + y, r * np.cos(turn)], -1)
    tri = []
    for (r0, y0), (r1, y1) in zip(outline[:-1], outline[1:]):
        a, b = ring(r0, y0), ring(r1, y1)
        tri += [np.stack([a[:-1], a[1:], b[1:]], 1), np.stack([a[:-1], b[1:], b[:-1]], 1)]
    tri = np.concatenate(tri)
    size = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    tri = tri[size > 1e-12]
    volume = np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()
    return tri if volume > 0 else tri[:, ::-1]


R = (.12 ** 2 + .5 ** 2) / .24
ogive_r = lambda y: np.sqrt(R ** 2 - y ** 2) - (R - .12)
SHAPES = {
    'tube, 48 around': (body([(0, -.5), (.12, -.5), (.12, .5), (0, .5)], 48), lambda q: abs(q[:, 1]) < .45, lambda q: unit(q * [1, 0, 1])),
    'tube, 24 around': (body([(0, -.5), (.12, -.5), (.12, .5), (0, .5)], 24), lambda q: abs(q[:, 1]) < .45, lambda q: unit(q * [1, 0, 1])),
    'ogive, 48 around': (body([(0, 0.)] + [(ogive_r(y), y) for y in np.linspace(0, .46, 14)] + [(0, .5)], 48), lambda q: (q[:, 1] > .04) & (q[:, 1] < .40),
                         lambda q: unit(np.stack([q[:, 0] / np.hypot(q[:, 0], q[:, 2]) * (np.hypot(q[:, 0], q[:, 2]) + R - .12), q[:, 1],
                                                  q[:, 2] / np.hypot(q[:, 0], q[:, 2]) * (np.hypot(q[:, 0], q[:, 2]) + R - .12)], 1)))}
for name, (tri, keep, true) in SHAPES.items():
    with p.step(name):
        write_stl('round.stl', tri)
        points = on(tri, keep, 12)
        normals = true(points)
        turns = [None if i % 4 == 0 or abs(normals[i, 2]) < .4 else float(rng.uniform(0, 360)) for i in range(len(points))]     # an angle does not turn a part on a wall
        places = list(zip(points, normals, turns))
        start_vehicle('round.stl')
        said = add_copies('latch', 'latch.grim', rows(places), 'x,y,z,angle')
        if not panel.build_button.isEnabled() or not panel.vehicle_parts()[1:]:
            print(f'{name}: can not be built: {said} | {panel.next_step_label.text()}')
            continue
        view = looks(az, el)[0]
        up = np.stack([view @ n for n in normals], -1)
        for shadow in (False, True):
            panel.shadow.setChecked(shadow); settle()
            found = build(f'round{int(shadow)}{len(tri)}.grim') - BODY
            wanted = truth(of(places), None, az, el)
            peak, wrong = np.abs(wanted).max(), np.abs(found - wanted).max(axis=(-1, -2))
            above = abs(np.degrees(np.arcsin(up))).min(axis=-1)            # of the nearest horizon of a point
            print(f"{name}, {'the body hides' if shadow else 'nothing hidden'}: off by {wrong.max() / peak:.1%} of the peak at most, {np.sqrt(np.mean(wrong ** 2)) / peak:.2%} on average; "
                  + ', '.join(f'{low} to {high} deg from a horizon {wrong[(above >= low) & (above < high)].max(initial=0) / peak:.1%}' for low, high in ((0, .2), (.2, .5), (.5, 1), (1, 3), (3, 8), (8, 90))), flush=True)

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-1000:])
print('all in', round(time.time() - began, 1), 's')
sys.stdout.flush()
from probe_kit import leave
leave(0)
