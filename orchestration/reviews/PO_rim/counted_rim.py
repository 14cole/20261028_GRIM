"""How much of the rear rim counts straight at the nose and beside it, and what takes the rest: counted_rim.py CHECKOUT

For a look along the axis every edge of the rim should count half. In a mesh of irregular triangles an edge can count less because its side of
the skin still leans, or because triangles ahead of it stand in the way. For the version of UPD-187 and later. "row": the triangles beside
the rim are a regular row, and irregular ones begin ahead of it, as where a mesher joins two pieces of a tube.
"""
from pathlib import Path

src = Path(__file__).resolve().with_name('irregular_rims.py')
exec(compile(src.read_text(encoding='utf-8').split("\nif __name__ == '__main__':")[0], str(src), 'exec'))


def with_row(profile, sides, shaken, seed, high=1.):
    """The irregular tube with a last row of rectangles, split in two triangles each, before the rim."""
    rear = profile[-2][1]
    mesh = rings([*profile[:-2], (profile[-2][0], rear + high), (0, rear + high)], sides, shaken, seed) / INCH
    tube = mesh[np.abs(mesh[..., 2] - (rear + high)).max(axis=1) > 1e-6]            # without its flat end
    radius = profile[-2][0]
    turn = 2 * np.pi * np.arange(sides + 1) / sides
    one, two = (np.stack([radius * np.cos(turn), radius * np.sin(turn), np.full(sides + 1, z)], 1) for z in (rear + high, rear))
    one[-1], two[-1] = one[0], two[0]
    a, b, c, d = one[:-1], one[1:], two[:-1], two[1:]
    middle = np.repeat([[0., 0., rear]], sides, 0)
    return np.concatenate([tube, np.stack([a, c, d], 1), np.stack([a, d, b], 1), np.stack([d, c, middle], 1)]) * INCH


def counted(mesh, angles):
    from GRIM_Backend.po.calculation import mesh_estimate as m
    body = m.MeshBody(m.MeshShape(mesh))
    low = mesh[..., 2].min()
    rim = np.abs(body._edge_middle[:, 2] - low) < 1e-6
    out = []
    for degrees in angles:
        t = np.radians(degrees)
        look = np.array([[np.sin(t) * math.cos(.3), np.sin(t) * math.sin(.3), np.cos(t)]])
        across = np.mod(np.arctan2(look @ body._edge_up.T, look @ body._edge_in.T), 2 * math.pi)
        across = np.where(across > math.pi + .5 * body._edge_angle, across - 2 * math.pi, across)
        above = np.stack([across, body._edge_angle - across])
        share = np.clip(.5 + .5 * above / body._edge_doubt.T[:, None], 0, 1).prod(axis=0)[0]
        side = np.argmin(above[:, 0], axis=0)
        near, face = above[side, 0, np.arange(len(side))], body._edge_faces[np.arange(len(side)), side]
        clear = body._occluder._rays_clear(body._edge_seen_from + body._edge_clear[np.arange(len(side)), side, None] * face,
                                           np.repeat(look, len(side), 0) + np.maximum(2 * m._ALONG_A_FACE - near, 0)[:, None] * face, body._occluder.bias, None)
        weight = body._edge_length[rim] / body._edge_length[rim].sum()
        out.append((float((share[rim] * weight).sum()), float((share[rim] * clear[rim] * weight).sum())))
    return out, int(rim.sum())


if __name__ == '__main__':
    angles = (0., .1, .5, 1., 2., 3.)
    print('share of the rim that counts, before | after what stands in the way is taken off; angles from the nose', *angles)
    for name, sides, shaken, seed, make in (('rocket', 36, 0, 0, rings), *(('rocket', sides, .28, seed, rings) for sides in (36, 72, 120) for seed in (1, 2, 3)),
                                            *(('rocket', sides, .28, seed, with_row) for sides in (24, 36, 72, 120) for seed in (1, 2))):
        got, count = counted(make(BODIES[name], sides, shaken, seed), angles)
        print(f"{name} {sides:3d} sides, {'regular' if not shaken else 'row' if make is with_row else 'irregular'} {seed}: " + '  '.join(f'{a:4.2f} | {b:4.2f}' for a, b in got))
