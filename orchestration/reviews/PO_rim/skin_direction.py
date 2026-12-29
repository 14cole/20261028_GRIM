"""How well the direction of the skin at a rim is found, where the true skin is known: skin_direction.py CHECKOUT

Tubes with their rear end cut straight or at a slant, as irregular triangles, as strips and as squares, and round holes through a block, whose skin is
hollow. Angle in degrees between the direction that the solver uses at each edge of the rim and the true skin there, root mean square and
largest, beside that of the flat triangle alone; and how far the skin rises over the middle of the edge, found and true, in inches.
"""
from pathlib import Path

src = Path(__file__).resolve().with_name('counted_rim.py')
exec(compile(src.read_text(encoding='utf-8').split("\nif __name__ == '__main__':")[0], str(src), 'exec'))


def slanted(mesh, degrees, rear, radius, over):
    """The tube's rear end cut at a slant: points move along the tube only, most at the end and none beyond the length OVER ahead of it."""
    p = mesh / INCH
    share = np.clip(1 - (p[..., 2] - rear) / over, 0, 1) * (np.hypot(p[..., 0], p[..., 1]) > 0)
    p[..., 2] += share * math.tan(math.radians(degrees)) * p[..., 0]
    return p * INCH


def squares(radius, length, sides, rows):
    """A tube of quads, each cut into two triangles; rows = 1: long strips. Both ends flat, at 0 and -length."""
    turn = 2 * np.pi * np.arange(sides + 1) / sides
    ring = lambda z: np.stack([radius * np.cos(turn), radius * np.sin(turn), np.full(sides + 1, z)], 1)
    levels, out = -length * np.arange(rows + 1) / rows, []
    for one, two in zip(levels, levels[1:]):
        a, b, c, d = ring(one)[:-1], ring(one)[1:], ring(two)[:-1], ring(two)[1:]
        out += [np.stack([a, c, d], 1), np.stack([a, d, b], 1)]
    for z, turned in ((0., False), (-length, True)):
        a, b = ring(z)[:-1], ring(z)[1:]
        middle = np.repeat([[0., 0., z]], sides, 0)
        out.append(np.stack([middle, b, a] if turned else [middle, a, b], 1))
    return np.concatenate(out) * INCH


def hole(tube, sides, low, high, radius, outer):
    """The skin of TUBE turned round, as a hole through a round block of radius OUTER, whose outside is strips."""
    p = tube / INCH
    skin = p[~((np.abs(p[..., 2] - low) < 1e-9).all(1) | (np.abs(p[..., 2] - high) < 1e-9).all(1))][:, ::-1]
    turn = 2 * np.pi * np.arange(sides + 1) / sides
    ring = lambda r, z: np.stack([r * np.cos(turn), r * np.sin(turn), np.full(sides + 1, z)], 1)
    out = [skin]
    for one, two in ((ring(outer, high), ring(outer, low)), (ring(outer, low), ring(radius, low)), (ring(radius, high), ring(outer, high))):
        a, b, c, d = one[:-1], one[1:], two[:-1], two[1:]
        out += [np.stack([a, c, d], 1), np.stack([a, d, b], 1)]
    return np.concatenate(out) * INCH


def judged(mesh, true, on_rim):
    """Angles and rises at the edges of the rim, on the side of the round skin."""
    from GRIM_Backend.po.calculation import mesh_estimate as m
    s = m.MeshShape(mesh)
    rim = on_rim(s.edges / INCH)
    ends, faces = s.edges[rim], s.edge_faces[rim]
    along = ends[:, 1] - ends[:, 0]
    along /= np.linalg.norm(along, axis=1)[:, None]
    normal, rise = true(ends.mean(1) / INCH)
    normal = normal - (normal * along).sum(1)[:, None] * along
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    own = s.normals[faces]
    side = np.argmax((own * normal[:, None]).sum(-1), axis=1)
    pick = np.arange(len(side)), side
    angle = lambda n: np.degrees(np.arccos(np.clip((n * normal).sum(-1), -1, 1)))
    found = getattr(s, 'edge_normals', s.normals[s.edge_faces])[rim][pick]
    raised = getattr(s, 'edge_rise', np.zeros((len(s.edges), 2)))[rim][pick] / INCH
    return angle(own[pick]), angle(found), raised, rise


if __name__ == '__main__':
    R = 4.
    tube = lambda middle: (np.stack([middle[:, 0], middle[:, 1], 0 * middle[:, 0]], 1) / np.hypot(middle[:, 0], middle[:, 1])[:, None], R - np.hypot(middle[:, 0], middle[:, 1]))
    hollow = lambda middle: tuple(-part for part in tube(middle))
    rim_of = lambda slope, rear: (lambda ends: (np.abs(ends[..., 2] - rear - slope * ends[..., 0]) < 1e-5).all(1) & (np.abs(np.hypot(ends[..., 0], ends[..., 1]) - R) < 1e-4).all(1))
    print('angle from the true skin at the rim: flat triangle alone, rms and largest | as used, rms and largest | rise over the edge in inches, as used and true')
    for kind in ('irregular', 'irregular hole', 'strips', 'squares', 'long strips'):
        for sides in (24, 36, 72):
            for cut in (0, 15, 30, 45):
                rows = []
                for seed in (1, 2, 3) if 'irregular' in kind else (0,):
                    if kind == 'irregular':
                        mesh, rear = rings([(0, 8), *BODIES['cone and tube'][1:2], (4, -60), (0, -60)], sides, .28, seed), -60.
                    elif kind == 'irregular hole':
                        mesh, rear = hole(rings([(0, 0), (4, 0), (4, -60), (0, -60)], sides, .28, seed), sides, -60., 0., 4., 5.), -60.
                    else:
                        count = {'strips': 12, 'squares': max(2, round(60 / (2 * math.pi * R / sides))), 'long strips': 1}[kind]
                        mesh, rear = squares(R, 60., sides, count), -60.
                    rows.append(judged(slanted(mesh, cut, rear, R, 24. if kind != 'long strips' else 60.), hollow if 'hole' in kind else tube, rim_of(math.tan(math.radians(cut)), rear)))
                own, found, raised, rise = (np.concatenate([np.atleast_1d(row[i]) for row in rows]) for i in range(4))
                print(f'{kind:14s} {sides:3d} sides, cut at {cut:2d} deg, {len(own):3d} edges: {np.sqrt((own ** 2).mean()):5.2f} {own.max():6.2f} | {np.sqrt((found ** 2).mean()):5.2f} {found.max():6.2f} | '
                      f'{raised.mean():6.3f} up to {raised.max():6.3f}, true {rise.mean():6.3f}')
