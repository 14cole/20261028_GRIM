"""Checks of the rule for thin roundings against the version before it.

rule_checks.py run CHECKOUT OUT.npz PART ...     parts: sweep, same, alone, turned
rule_checks.py compare OLD.npz NEW.npz

sweep    a fin and a bar whose rounding lies at the origin, 0.4 to 20 GHz in steps of 0.5%: what the rule adds must change smoothly with frequency
same     bodies without a tight rounding: nothing may change
alone    each frequency by itself gives what a run over several gives
turned   the same body turned and moved in space gives the same level
"""
import sys
from pathlib import Path
import numpy as np
INCH = .0254


def closed(points, low, high, flip=False):
    """Prism over an outline (x, z), counterclockwise, from y = low to high; the ends are fans."""
    p = np.asarray(points, float); n = len(p); a, b = np.c_[p[:, 0], np.full(n, low), p[:, 1]], np.c_[p[:, 0], np.full(n, high), p[:, 1]]; out = []
    for i in range(n): j = (i + 1) % n; out += [[a[i], a[j], b[j]], [a[i], b[j], b[i]]]
    for c, turn in ((a, 0), (b, 1)):
        m = c.mean(0)
        for i in range(n): j = (i + 1) % n; out.append([m, c[i], c[j]] if turn else [m, c[j], c[i]])
    tri = np.array(out); volume = np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum(); return tri if volume > 0 else tri[:, ::-1]


def turned(line, sides):
    t = 2 * np.pi * np.arange(sides + 1) / sides; out = []; ring = lambda r, z: np.stack([r * np.cos(t), r * np.sin(t), np.full(sides + 1, z)], 1)
    for (r, z), (s, w) in zip(line, line[1:]):
        a, b = ring(r, z), ring(s, w)
        for i in range(sides): out += [q for q in ([a[i], a[i + 1], b[i + 1]], [a[i], b[i + 1], b[i]]) if np.linalg.norm(np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))) > 1e-14]
    tri = np.array(out); volume = np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum(); return tri if volume > 0 else tri[:, ::-1]


def run(parts):
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    fields = lambda tri, looks, ghz, **o: MeshBody(MeshShape(tri), bounces=o.pop('bounces', 1)).fields(looks, ghz, workers=2, **o); out = {}
    fan = lambda az, el=0.: np.c_[np.cos(np.radians(az)) * np.cos(np.radians(el)), np.sin(np.radians(az)) * np.cos(np.radians(el)), np.full(np.size(az), np.sin(np.radians(el)))]
    looks = np.r_[fan(np.array([0., 7., 20., 40.])), fan(np.array([0., 7., 20., 40.]), 12.), fan(np.array([0., 7.]), 40.)]; half = lambda r, steps, back: np.r_[np.c_[r * np.cos(np.linspace(-np.pi / 2, np.pi / 2, steps + 1)) - r, r * np.sin(np.linspace(-np.pi / 2, np.pi / 2, steps + 1))], [[-back, r], [-back, -r]]]
    if 'sweep' in parts:
        f = .4 * 1.005 ** np.arange(785); out['sweep f'] = f
        for name, tri in (('fin 0.25 in, 12 steps', closed(half(.125 * INCH, 12, 8 * INCH), 0., 16 * INCH)), ('fin 0.6 in, 24 steps', closed(half(.3 * INCH, 24, 8 * INCH), 0., 16 * INCH)), ('fin 0.6 in, 3 steps', closed(half(.3 * INCH, 3, 8 * INCH), 0., 16 * INCH))): out['sweep ' + name] = fields(tri, looks, f)[:, :, :2]
        r, w = .25 * INCH, 4 * INCH; t = np.linspace(0, np.pi / 2, 9); fillet = np.r_[np.c_[r * np.cos(t) - r, r * np.sin(t) - r], [[-w, 0.], [-w, -w], [0., -w]]]; out['sweep bar with one 0.25 in fillet, 8 steps'] = fields(closed(fillet, 0., 12 * INCH), fields.__defaults__ or np.r_[fan(np.array([0., 5., 20.]), 45.), fan(np.array([0., 5., 20.]), 25.)], f)[:, :, :2]
    if 'same' in parts:
        ogive = [(0., 48 * INCH)] + [(np.sqrt((74 * INCH) ** 2 - (z * INCH) ** 2) - 66 * INCH, z * INCH) for z in np.linspace(33.2, 0, 24)]; ogive[0] = (0., np.sqrt(74 ** 2 - 66 ** 2) * INCH); ball = lambda r: [(r * np.sin(v), r * np.cos(v)) for v in np.linspace(0, np.pi, 49)]
        around = np.r_[fan(np.arange(0., 360., 15.)), fan(np.arange(0., 360., 30.), 35.), [[0., 0., 1.], [0., 0., -1.], [.05, 0., .99874922]]]; box = closed([[-.3, -.1], [.3, -.1], [.3, .1], [-.3, .1]], -.2, .2)
        cases = {'box': (box, [1., 3., 10.]), 'cylinder, 36 sides, flat ends': (turned([(0., .5), (.1, .5), (.1, -.5), (0., -.5)], 36), [1., 3., 10.]), 'cylinder, 144 sides': (turned([(0., .5), (.1, .5), (.1, -.5), (0., -.5)], 144), [3., 10.]), 'ogive with a flat base, 48 sides': (turned(ogive + [(0., 0.)], 48), [3., 10.]), 'ball of 0.3 m, 48 by 48': (turned(ball(.3), 48), [2., 5., 10.]), 'fin 2 in thick (1.7 wavelengths of radius at 20 GHz)': (closed(half(1. * INCH, 24, 10 * INCH), 0., .3), [10., 20.])}
        for name, (tri, ghz) in cases.items(): out['same ' + name] = np.concatenate([fields(tri, around, ghz)[:, :, :2], fields(tri, around[::3], ghz[:1], bounces=3)[:, :, :2].repeat(len(ghz), 1)])
    if 'alone' in parts:
        tri = closed(half(.125 * INCH, 12, 8 * INCH), 0., 16 * INCH); ghz = [.8, 1.5, 3., 6., 12.]; whole = fields(tri, looks, ghz); single = np.concatenate([fields(tri, looks, [g]) for g in ghz], 1); back = fields(tri, looks, ghz[::-1])[:, ::-1]; print('alone: largest difference to a run over five frequencies, of the largest field:', float(np.abs(whole - single).max() / np.abs(whole).max()), 'in the other order', float(np.abs(whole - back).max() / np.abs(whole).max()))
    if 'turned' in parts:
        rng = np.random.default_rng(5); tri = closed(half(.125 * INCH, 12, 8 * INCH), 0., 16 * INCH)
        for ghz in (1.5, 6.):
            base = np.linalg.norm(fields(tri, looks, [ghz])[:, 0], axis=1) if fields(tri, looks[:1], [ghz]).shape[2] == 4 else np.sqrt((np.abs(fields(tri, looks, [ghz])[:, 0]) ** 2 * [1, 1, 2][:fields(tri, looks[:1], [ghz]).shape[2]]).sum(1)); worst = 0.
            for _ in range(4):
                q, _r = np.linalg.qr(rng.normal(size=(3, 3))); q *= np.sign(np.linalg.det(q)); got = fields(tri @ q.T + rng.uniform(-1, 1, 3), looks @ q.T, [ghz])[:, 0]; got = np.sqrt((np.abs(got) ** 2 * [1, 1, 2][:got.shape[1]]).sum(1)) if got.shape[1] < 4 else np.linalg.norm(got, axis=1); worst = max(worst, float(np.abs(20 * np.log10(got / base)).max()))
            print(f'turned: {ghz:g} GHz, largest change of the total level in four other positions: {worst:.2g} dB')
    return out


if sys.argv[1] == 'run':
    sys.path.insert(0, sys.argv[2]); sys.path.insert(1, sys.argv[2] + '/tools/GHOST'); np.savez(sys.argv[3], **run(sys.argv[4:])); print('done', Path(sys.argv[2]).name)
else:
    a, b = np.load(sys.argv[2]), np.load(sys.argv[3]); f = a['sweep f'] if 'sweep f' in a.files else None
    for key in [k for k in a.files if k != 'sweep f' and k in b.files]:
        x, y = a[key], b[key]
        if key.startswith('same'): d = np.abs(y - x).max() / np.abs(x).max(); print(f'{key}: ' + ('the same to the last digit' if d == 0 else f'largest difference {d:.2g} of the largest field'))
        else:
            for p, pol in enumerate(('VV', 'HH')):
                add = (y - x)[:, :, p]; top = np.abs(add).max(1); step = np.abs(np.diff(add, axis=1)); own = np.abs(y[:, :, p]); part = step / np.maximum(np.minimum(own[:, 1:], own[:, :-1]), 1e-12); k = np.unravel_index(np.argmax(step / np.maximum(top[:, None], 1e-12)), step.shape); where = f[np.any(np.abs(add) > 1e-3 * np.maximum(top[:, None], 1e-12), axis=0)]
                print(f'{key} {pol}: adds something from {where.min():.2f} to {where.max():.2f} GHz' if where.size else f'{key} {pol}: adds nothing', f'| largest step between neighbors {step[k] / max(top[k[0]], 1e-12):.3f} of what it adds, look {k[0]} at {f[k[1]]:.2f} GHz')
