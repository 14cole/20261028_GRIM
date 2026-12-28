"""What the bends that GRIM takes for edges on smooth skin do to the estimate, in meshes of irregular triangles.

    false_edges.py CHECKOUT

A turn of 10 to 30 degrees between two triangles counts as an edge where the skin beside it does not keep turning (CREASE_DEG). In an irregular
mesh of a round tube that happens by chance. Each mesh is solved as it is, and with only turns above 30 degrees as edges, and both are compared
with GHOST's exact solver, 0 to 90 degrees from the nose in steps of 1 degree: off on average (dB), and the mean distance (dB).
"""
from pathlib import Path

src = Path(__file__).resolve().with_name('irregular_rims.py')
exec(compile(src.read_text(encoding='utf-8').split("\nif __name__ == '__main__':")[0], str(src), 'exec'))
ASPECTS = np.arange(0., 90.5, 1.)


def one_of(job):
    name, ghz, sides, shaken, creases = job
    if sides == 0:
        return job, exact(BODIES[name], ghz, None), 0, 0
    from GRIM_Backend.po.calculation import mesh_estimate as m
    m.CREASE_DEG = 10. if creases else m.SHARP_EDGE_DEG                  # each time: a process solves several meshes
    shape = m.MeshShape(rings(BODIES[name], sides, shaken, 3))
    t = np.radians(ASPECTS)
    looks = np.stack([np.sin(t) * math.cos(.7), np.sin(t) * math.sin(.7), np.cos(t)], 1)
    field = np.abs(m.MeshBody(shape).fields(looks, [ghz], workers=1)[:, 0, :2].T)
    bends = shape.edge_angle - math.pi < math.radians(30)
    long = np.linalg.norm(shape.edges[bends][:, 1] - shape.edges[bends][:, 0], axis=1).sum() / INCH
    return job, field, int(bends.sum()), long


if __name__ == '__main__':
    level = lambda field: 10 * np.log10(4 * np.pi * np.maximum(field, 1e-9) ** 2)
    jobs, cases = [], [('rocket', 1.5), ('rocket', 3.), ('cone and tube', 1.5), ('wide', 1.5)]
    for name, ghz in cases:
        jobs += [(name, ghz, 0, 0, 0)] + [(name, ghz, sides, shaken, creases) for sides in (18, 24, 36) for shaken, creases in ((0, 1), (.1, 1), (.1, 0), (.28, 1), (.28, 0))]
    found = {}
    with ProcessPoolExecutor(4) as pool:
        for job, field, count, long in pool.map(one_of, jobs):
            found[job] = level(field), count, long
    for name, ghz in cases:
        truth = found[name, ghz, 0, 0, 0][0]
        print(f'== {name}, {ghz:g} GHz')
        for sides in (18, 24, 36):
            for shaken, creases in ((0, 1), (.1, 1), (.1, 0), (.28, 1), (.28, 0)):
                got, count, long = found[name, ghz, sides, shaken, creases]
                off, words = got - truth, []
                for low, high in ((0, 3), (4, 30), (31, 75), (76, 90)):
                    part = (ASPECTS >= low) & (ASPECTS <= high)
                    mean = [10 * np.log10(np.mean(10 ** (got[i, part] / 10)) / np.mean(10 ** (truth[i, part] / 10))) for i in (0, 1)]
                    words.append(f'{low}-{high}: {mean[0]:+5.1f} / {mean[1]:+5.1f} ({np.abs(off[:, part]).mean():4.1f})')
                kind = 'regular' if not shaken else f'shaken {shaken:4.2f}'
                print(f"   {sides:3d} sides, {kind:11s} {'as it is   ' if creases else 'only above 30'} {count:4d} bends, {long:5.0f} in | " + ' | '.join(words))
