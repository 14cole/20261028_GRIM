"""Jumps between neighboring looks near the nose, and left against right: fine_steps.py CHECKOUT [workers=N]

The pointed rocket and the cone and tube of irregular_rims.py in irregular triangles, from 4 degrees left of the nose to 4 degrees right of it in steps of
0.05 degrees, in two planes. Said are the largest change from one look to the next and the largest difference between a look and its mirror image, in dB,
where the level is within 25 dB of the strongest one; and for a sphere, which has no edge at all, that it is solved.
"""
from pathlib import Path

src = Path(__file__).resolve().with_name('irregular_rims.py')
exec(compile(src.read_text(encoding='utf-8').split("\nif __name__ == '__main__':")[0], str(src), 'exec'))


def one(job):
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    name, sides, seed, ghz = job
    body = MeshBody(MeshShape(rings(BODIES[name], sides, .28, seed)))
    angle = np.radians(np.arange(-4, 4.001, .05))
    found = []
    for plane in (0., 40.):
        c, s = math.cos(math.radians(plane)), math.sin(math.radians(plane))
        looks = np.stack([np.sin(angle) * c, np.sin(angle) * s, np.cos(angle)], 1)
        found.append(20 * np.log10(np.maximum(np.abs(body.fields(looks, [ghz], workers=1)[:, 0, :2]), 1e-12)))
    return job, np.stack(found)


if __name__ == '__main__':
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    jobs = [(name, sides, seed, ghz) for name in ('rocket', 'cone and tube') for sides, ghz in ((24, 1.5), (36, 1.5), (72, 1.5), (72, 3.)) for seed in (1, 2)]
    count = next((int(part[8:]) for part in sys.argv[2:] if part.startswith('workers=')), 4)
    with ProcessPoolExecutor(count) as pool:
        for (name, sides, seed, ghz), level in pool.map(one, jobs):
            strong = level > level.max() - 25
            step = np.abs(np.diff(level, axis=1)) * (strong[:, 1:] & strong[:, :-1])
            other = np.abs(level - level[:, ::-1]) * (strong & strong[:, ::-1])
            print(f'{name:14s} {sides:3d} sides, mesh {seed}, {ghz:g} GHz: largest step {step.max():5.2f} dB, left against right {other.max():5.2f} dB', flush=True)
    turn, up = np.meshgrid(np.linspace(0, 2 * np.pi, 41), np.linspace(0, np.pi, 21))
    ball = np.stack([np.sin(up) * np.cos(turn), np.sin(up) * np.sin(turn), np.cos(up)], -1) * .2
    a, b, c, d = ball[:-1, :-1], ball[1:, :-1], ball[1:, 1:], ball[:-1, 1:]
    mesh = np.concatenate([np.stack(t, -2).reshape(-1, 3, 3) for t in ((a, b, c), (a, c, d))])
    mesh = mesh[np.linalg.norm(np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1) > 1e-12]
    shape = MeshShape(mesh)
    field = MeshBody(shape).fields(np.array([[1., 0, 0], [0, 0, 1.]]), [6.], workers=1)
    print(f'sphere with {len(shape.edges)} edges: {np.round(20 * np.log10(np.abs(field[:, 0, :2])) + 10 * np.log10(4 * np.pi), 2).tolist()} dBsm, optics {10 * math.log10(math.pi * .04):.2f}')
