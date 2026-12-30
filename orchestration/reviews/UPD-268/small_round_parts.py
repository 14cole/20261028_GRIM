"""small_round_parts.py CHECKOUT: vehicles that have no round body, but small round parts: a flying wing, an oval and a square fuselage, each with one or
two round pods. "Solve the round body with GHOST" is for the round body that most of the vehicle is; what does the search find here?
"""
import os, sys
keep = sys.argv; sys.argv = [keep[0], keep[1], '1', '0']; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'UPD-216', 'fine_skin_large_fins.py'), encoding='utf-8').read().split('lost, off, spent')[0]); sys.argv = keep
X = np.array([[0., 0, 1], [0, 1, 0], [-1, 0, 0]])                                                                # from an axis along z to one along x


def pod(radius, length, place, sides=36):
    nose = 3 * radius; line = [(0., length)] + [(radius * np.sqrt(1 - (1 - v) ** 2), length - nose * v) for v in np.linspace(.1, 1., 8)]
    return turned([*line, (radius, 0.), (0., 0.)], sides, length / 20) @ X + np.asarray(place, float)


def tube(outline, low, high, rows):
    """A straight body with this outline (y, z), counterclockwise, from x = low to high, with flat ends."""
    p = np.asarray(outline, float); q = np.roll(p, -1, axis=0); x = np.linspace(low, high, rows + 1); t = []
    at = lambda v, w: np.column_stack([np.full(len(w), v), w])
    for a, b in zip(x, x[1:]): t += [np.stack([at(a, p), at(b, p), at(b, q)], 1), np.stack([at(a, p), at(b, q), at(a, q)], 1)]
    for v, one, two in ((low, q, p), (high, p, q)): t.append(np.stack([np.tile([v, 0., 0.], (len(p), 1)), at(v, one), at(v, two)], 1))
    return np.concatenate(t)


round_ = lambda a, b, n=48: [(a * np.cos(v), b * np.sin(v)) for v in 2 * np.pi * np.arange(n) / n]
box = lambda a, b: [(-a, -b), (a, -b), (a, b), (-a, b)]
bodies = {'flying wing': tube(box(1., .015), 0., .5, 1), 'oval fuselage': tube(round_(.12, .07), 0., 2., 40), 'square fuselage': tube(box(.08, .08), 0., 2., 1), 'nearly round, 4%': tube(round_(.1, .096), 0., 2., 40)}
pods = {'no pod': [], 'one pod below': [(.03, .6, (.0, 0., -1.))], 'two pods': [(.03, .6, (.0, .4, -1.)), (.03, .6, (.0, -.4, -1.))], 'one large pod below': [(.06, 1.2, (.0, 0., -1.))]}
for name, body in bodies.items():
    low = body[..., 2].min()
    for what, many in pods.items():
        t = np.concatenate([body, *(pod(r, l, (x, y, low - r)) for r, l, (x, y, _) in many)]); shape = MeshShape(t)
        try: found = rb.find_round_body(shape.triangles, shape.skin)
        except rb.PartsApart: found = 'parts that lie apart'
        area = lambda v: .5 * np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1).sum()
        share = sum(area(pod(r, l, (0, 0, 0))) for r, l, _ in many) / area(t)
        print(f'{os.path.basename(tree)} {name:18s} {what:20s} ({100 * share:2.0f}% of the skin is round): ' + (found if isinstance(found, str) else 'none' if found is None else f'a round body, radius {1e3 * found.outline[:, 0].max():.1f} mm, length {1e3 * np.ptp(found.outline[:, 1]):.0f} mm'), flush=True)
