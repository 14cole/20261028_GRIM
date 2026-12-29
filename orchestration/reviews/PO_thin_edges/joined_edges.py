"""Trials for a rule: how many edges stand for a finely meshed rounding? joined_edges.py CHECKOUT PART

rim GHZ   the 96 in rocket body with a small fillet on its rear rim, seen from 0 to 30 degrees off the nose
bar       a long square bar, 6 in, with fillets on its corners, seen from 15 to 45 degrees off the normal of a side
fin       a long fin, 12 in deep, with a half-round front edge, seen from 0 to 30 degrees off its plane

Nothing in GRIM is changed. The skin stays finely meshed, as GRIM sees it today. Added are the edge returns of an outline with K corners in place of the
rounding, whose sides touch its arc: K edges that share its bend. "every" counts each small bend of the mesh as an edge of its own instead. The exact
answers are GHOST's. Printed is PO less exact in dB, on average, and the share of looks within 3 dB; HH | VV. Each part takes less than a minute.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
FILE = HERE.parent / 'thin_edges.py'
exec(compile(FILE.read_text(encoding='utf-8').split("\nif __name__ == '__main__':")[0], str(FILE), 'exec'), globals())
WHOLE = mesh_estimate._fringe


def fields(triangles, looks, ghz, edges=True, least=mesh_estimate.SHARP_EDGE_DEG):
    """PO without bounces; the edges are the bends above LEAST degrees."""
    old = mesh_estimate.SHARP_EDGE_DEG
    mesh_estimate.SHARP_EDGE_DEG = least
    mesh_estimate._fringe = WHOLE if edges else lambda angle, look: tuple(0 * part for part in WHOLE(angle, look))
    try:
        return MeshBody(MeshShape(triangles), bounces=1).fields(looks, [ghz], workers=1)[:, 0, :2]
    finally:
        mesh_estimate.SHARP_EDGE_DEG, mesh_estimate._fringe = old, WHOLE


def edge_returns(triangles, looks, ghz):
    return fields(triangles, looks, ghz, least=20.) - fields(triangles, looks, ghz, edges=False, least=20.)


def db(field, span=1.):
    return (20 * np.log10(np.maximum(np.abs(field), 1e-9) / span) + 10 * math.log10(4 * math.pi)).T


def arc(x, y, r, start, total, steps):
    return [(x + r * math.cos(v), y + r * math.sin(v)) for v in np.radians(start + np.linspace(0, total, steps + 1))]


def corners(x, y, r, start, total, many):
    """The corners of an outline whose sides touch the arc."""
    step = math.radians(total / many)
    far = r / math.cos(step / 2)
    return [(x + far * math.cos(math.radians(start) + (i + .5) * step), y + far * math.sin(math.radians(start) + (i + .5) * step)) for i in range(many)]


def told(off, *groups):
    return ' '.join(f'{off[some].mean():+6.1f}' for some in groups) + f' {100 * np.mean(np.abs(off[np.any(groups, axis=0)]) <= 3):3.0f}%'


def turned(line, sides=36):
    around, out = 2 * np.pi * np.arange(sides + 1) / sides, []
    ring = lambda r, z: np.stack([r * np.cos(around), r * np.sin(around), np.full(sides + 1, z)], 1)
    for (r, z), (s, w) in zip(line, line[1:]):
        a, b = ring(r, z), ring(s, w)
        for i in range(sides):
            if s > 0:
                out.append((a[i], b[i], b[i + 1]))
            if r > 0:
                out.append((a[i], b[i + 1], a[i + 1]))
    out = np.array(out)
    middle = np.array([0, 0, np.mean([z for _r, z in line])])
    inward = np.einsum('ij,ij->i', np.cross(out[:, 1] - out[:, 0], out[:, 2] - out[:, 0]), out.mean(1) - middle) < 0
    out[inward] = out[inward][:, ::-1]
    return out * INCH


def rim(ghz):
    rims = base('irregular_rims.py')
    nose = [tuple(map(float, p)) for p in rims['BODIES']['rocket']][:-2]
    aspects = np.arange(0., 31.)
    rims['ASPECTS'] = aspects
    t = np.radians(aspects)
    looks = np.stack([np.sin(t) * math.cos(.01), np.sin(t) * math.sin(.01), np.cos(t)], 1)
    groups = aspects <= 3, (aspects >= 3) & (aspects <= 10), (aspects >= 10)
    print('rear rim with a fillet: averages from 0 to 3, 3 to 10 and 10 to 30 degrees off the nose, share of all looks')
    plain = turned(nose + [(4., -96.), (0., -96.)])
    curve = fields(plain, looks, ghz, least=1.) - fields(plain, looks, ghz)           # the bends of the body itself
    for r in (.0625, .125, .25, .5):
        line = nose + arc(4 - r, -96 + r, r, 0, -90, 6) + [(0., -96.)]
        right = db(rims['exact'](np.array(line), ghz, None).T)
        mesh = turned(line)
        now = fields(mesh, looks, ghz)
        ways = {'today': now, 'every': fields(mesh, looks, ghz, least=1.) - curve}
        ways.update({f'K={many}': now + edge_returns(turned(nose + corners(4 - r, -96 + r, r, 0, -90, many) + [(0., -96.)]), looks, ghz) for many in (1, 2, 3)})
        print(f'  {ghz:g} GHz, radius {r:g} in = {r * ghz / WAVE:.3f} wavelength')
        for name, field in ways.items():
            off = db(field) - right
            print(f'    {name:6s} {told(off[1], *groups)} | {told(off[0], *groups)}', flush=True)


def long_shape(title, cases, angles, some, fine, coarse, many):
    wings['ANGLES'] = angles.tolist()
    a = np.radians(angles)
    looks = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
    print(title)
    for size in cases:
        for ghz in (1.5, 3., 6., 10.):
            line, radius = fine(size)
            right = wings['exact'](line, ghz)
            mesh = wings['wing'](line)
            now = fields(mesh, looks, ghz)
            own = edge_returns(mesh, looks, ghz)                                       # of a sharp rear edge, which the other outline has, too
            ways = {'today': now, 'every': fields(mesh, looks, ghz, least=1.)}
            ways.update({f'K={k}': now - own + edge_returns(wings['wing'](coarse(size, k)), looks, ghz) for k in many})
            row = []
            for name, field in ways.items():
                off = db(field, SPAN) - right
                row.append(f'{name} {told(off[1], some)} | {told(off[0], some)}')
            print(f'  {size:6g} in, {ghz:4g} GHz, radius {radius * ghz / WAVE:.3f} wavelength: ' + ';  '.join(row), flush=True)


def bar():
    spots = ((1, 1, 90), (1, -1, 0), (-1, -1, -90), (-1, 1, -180))

    def outline(r, part, many):
        out = []
        for x, y, start in spots:
            out += part(x * (3 - r), y * (3 - r), r, start, -90, many)
        return np.array(out + out[:1])

    angles = np.arange(0., 46.)
    long_shape('square bar, by the radius of its fillets', (.0625, .125, .25, .5, 1.), angles, angles >= 15,
               lambda r: (outline(r, arc, 12), r), lambda r, many: outline(r, corners, many), (1, 2, 3))


def fin():
    def coarse(thick, many):
        h = thick / 2
        return np.array([(-6., 0.), (-6 + 2 * thick, h), *corners(6 - h, 0, h, 90, -180, many), (-6 + 2 * thick, -h), (-6., 0.)])

    angles = np.arange(0., 31.)
    long_shape('fin, by its thickness', (.25, .5, 1.), angles, angles >= 0, lambda thick: (fin_section(12, thick, 24), thick / 2), coarse, (2, 3, 4))


if __name__ == '__main__':
    part = sys.argv[2]
    rim(float(sys.argv[3])) if part == 'rim' else {'bar': bar, 'fin': fin}[part]()
