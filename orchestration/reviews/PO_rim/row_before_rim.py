"""Tubes whose last row of triangles before the rim is regular, with irregular ones ahead: row_before_rim.py CHECKOUT [GHZ]

Level near the nose less that of GHOST's exact solver, in dB, VV and HH. A mesher makes such meshes where a tube is in two pieces.
"""
from pathlib import Path

src = Path(__file__).resolve().with_name('counted_rim.py')
exec(compile(src.read_text(encoding='utf-8').split("\nif __name__ == '__main__':")[0], str(src), 'exec'))
ASPECTS = np.array([0., .1, .25, .5, 1., 1.5, 2., 3.])
GHZ = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5


def solve(job):
    from GRIM_Backend.po.calculation import mesh_estimate as m
    kind, sides, seed, high = job
    if kind == 'exact':
        return job, exact(BODIES['rocket'], GHZ, None)
    mesh = with_row(BODIES['rocket'], sides, .28, seed, high) if kind == 'row' else rings(BODIES['rocket'], sides, .28 if seed else 0, seed)
    t = np.radians(ASPECTS)
    looks = np.stack([np.sin(t) * math.cos(.3), np.sin(t) * math.sin(.3), np.cos(t)], 1)
    return job, np.abs(m.MeshBody(m.MeshShape(mesh)).fields(looks, [GHZ], workers=1)[:, 0, :2].T)


if __name__ == '__main__':
    level = lambda field: 10 * np.log10(4 * np.pi * np.maximum(field, 1e-9) ** 2)
    jobs = [('exact', 0, 0, 0), *(('regular', sides, 0, 0) for sides in (36, 72)),
            *(('row', sides, seed, high) for sides in (24, 36, 72, 120) for seed, high in ((1, .6), (2, 2.))),
            *(('irregular', sides, seed, 0) for sides in (36, 72, 120) for seed in (1, 2, 3))]
    with ProcessPoolExecutor(4) as pool:
        found = dict(pool.map(solve, jobs))
    truth = level(found[jobs[0]])
    print(f'{GHZ:g} GHz, angles from the nose', *ASPECTS)
    for job in jobs[1:]:
        off = level(found[job]) - truth
        print(f'{job[0]:9s} {job[1]:3d} sides, {job[2]}: ' + ' | '.join(' '.join(f'{x:+6.1f}' for x in off[i]) for i in (0, 1)) + f'   within 3 dB {np.mean(np.abs(off) <= 3) * 100:.0f}%')
