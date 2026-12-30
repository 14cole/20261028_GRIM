"""alone_or_together.py CHECKOUT SEED SECONDS [show] [edges]: random bodies with bounces (finned rockets, hollow pipes, corners of curved plates, several solids), bare or with several coatings, all bounces.
Each at two to five frequencies in any order, some twice, with one or two workers: is every frequency the same as when it runs alone? Also what is told of rays that go on after the last bounce. With `edges` without bounces, so only the surface and the edges count.
alone_or_together.py same OLD NEW SEED SECONDS: one frequency at a time in two checkouts: the same numbers?"""
import subprocess
import sys
import time

sys.dont_write_bytecode = True
import numpy as np                                                       # noqa: E402


def turned(line, n, turn=0.):
    """Triangles of a closed profile (radius, z), drawn so that the solid lies to its left, turned around z."""
    a = 2 * np.pi * np.arange(n) / n + turn
    line = np.asarray(line, float)
    at = np.stack([line[:, None, 0] * np.cos(a), line[:, None, 0] * np.sin(a), np.repeat(line[:, 1:], n, 1)], -1)
    p, q = at[:-1], at[1:]
    pn, qn = np.roll(p, -1, 1), np.roll(q, -1, 1)
    t = np.concatenate([np.stack([p, pn, qn], 2).reshape(-1, 3, 3), np.stack([p, qn, q], 2).reshape(-1, 3, 3)])
    return t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-14]


def outward(t):
    return t if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else t[:, ::-1]


def block(size, cuts=1):
    """A box around the origin, each face in cuts x cuts squares."""
    out = []
    grid = np.linspace(-.5, .5, cuts + 1)
    for axis in range(3):
        for side in (-.5, .5):
            for i in range(cuts):
                for j in range(cuts):
                    c = np.zeros((4, 3))
                    c[:, axis] = side
                    c[:, (axis + 1) % 3] = grid[[i, i + 1, i + 1, i]]
                    c[:, (axis + 2) % 3] = grid[[j, j, j + 1, j + 1]]
                    c = c if side > 0 else c[::-1]
                    out += [c[[0, 1, 2]], c[[0, 2, 3]]]
    return np.array(out) * np.asarray(size, float)


def rotation(rng):
    q = rng.normal(size=4)
    w, x, y, z = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def body(rng):
    """(name, triangles in meters)"""
    kind = rng.choice(['rocket', 'pipe', 'corner', 'solids'])
    n = int(rng.choice([12, 16, 24, 32]))
    if kind == 'rocket':
        R, L = rng.uniform(.04, .1), rng.uniform(.6, 1.4)
        s = np.linspace(0, 1, int(rng.integers(4, 10)))
        nose = np.column_stack([R * np.sqrt(1 - (1 - s) ** 2), L - .25 * L * s])
        parts = [outward(turned(np.concatenate([nose, [[R, 0.], [0., 0.]]]), n))]
        fins = int(rng.integers(2, 6))
        chord, span, thick, bevel = rng.uniform(.08, .2), rng.uniform(.05, .14), rng.uniform(.004, .012), rng.uniform(0., .4)
        for i in range(fins):
            f = block((span, thick, chord), int(rng.integers(1, 4)))
            edge = abs(f[..., 2]) > .5 * chord - 1e-9
            f[..., 1][edge] *= 1 - bevel                                  # a wedge toward the front and rear edge
            f += [R + .5 * span - .004, 0, .5 * chord + .01]
            c, s_ = np.cos(2 * np.pi * i / fins + .1), np.sin(2 * np.pi * i / fins + .1)
            parts.append(f @ np.array([[c, s_, 0], [-s_, c, 0], [0, 0, 1.]]))
    elif kind == 'pipe':
        R, L = rng.uniform(.05, .15), rng.uniform(.1, .6)
        wall, bottom, flare = rng.uniform(.05, .3) * R, rng.uniform(.05, .4) * L, rng.uniform(-.3, .3) * R
        inner = np.column_stack([np.linspace(R - wall, R - wall + min(flare, .8 * wall), 5)[::-1], np.linspace(bottom, L, 5)[::-1]])
        line = np.concatenate([[[0., 0.], [R, 0.], [R, L]], inner, [[0., bottom]]])
        parts = [outward(turned(line, n))]
    elif kind == 'corner':
        a, b = rng.uniform(.15, .4, 2)
        parts = [block((a, b, .01), int(rng.integers(1, 5))), block((a, .01, b), int(rng.integers(1, 5))) + [0, .5 * b, .5 * b - .004]]
        if rng.random() < .5:
            parts.append(block((.01, b, b), 2) + [.5 * a, 0, .5 * b])
        if rng.random() < .6:                                             # one plate bent to a curve
            t = np.concatenate([outward(turned([[0., -.5 * a], [.5 * b, -.5 * a], [.5 * b, .5 * a], [0., .5 * a]], n))])[:, :, [2, 0, 1]]
            parts.append(t + [0, -.2 * b, .5 * b + .02])
    else:
        parts = []
        for i in range(int(rng.integers(2, 4))):
            r = rng.uniform(.04, .12)
            s = np.linspace(0, np.pi, int(rng.integers(5, 13)))
            t = outward(turned(np.column_stack([r * np.sin(s), r * np.cos(s)]), n)) if rng.random() < .5 else block(rng.uniform(.08, .3, 3), int(rng.integers(1, 4)))
            parts.append(t @ rotation(rng) + rng.uniform(-.2, .2, 3) + [0, 0, .32 * i])
    return kind, np.concatenate(parts) @ rotation(rng), np.repeat(np.arange(len(parts)), [len(p) for p in parts])


if sys.argv[1] == 'same':
    old, new, seed, seconds = sys.argv[2:6]
    out = [subprocess.run([sys.executable, '-W', 'ignore', __file__, t, seed, seconds, 'values', limit], capture_output=True, text=True) for t, limit in ((old, 'none'),)]
    count = out[0].stdout.count('\n')
    out.append(subprocess.run([sys.executable, '-W', 'ignore', __file__, new, seed, '100000', 'values', str(count)], capture_output=True, text=True))
    a, b = (dict(line.split(' ', 1) for line in o.stdout.splitlines()) for o in out)
    different = [k for k in a if a[k] != b.get(k)]
    print(f'{len(a)} bodies at one frequency, {old.rsplit("/", 1)[-1]} and {new.rsplit("/", 1)[-1]}: {len(different)} with other numbers {different[:10]}' + ''.join(o.stderr[-300:] for o in out))
    sys.exit()

tree, seed, seconds = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
values, show = 'values' in sys.argv, 'show' in sys.argv
most = int(sys.argv[5]) if values and sys.argv[5] != 'none' else 10 ** 9
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape  # noqa: E402
import hashlib                                                            # noqa: E402

begun, done, worst, wrong, kinds, moved, told_wrong, share = time.time(), 0, 0., [], {}, 0, 0, []
while time.time() - begun < seconds and done < most:
    rng = np.random.default_rng([seed, done])
    kind, t, part = body(rng)
    size = np.ptp(t.reshape(-1, 3), axis=0).max()
    top = rng.uniform(4., 11.) * .2998 / size                             # 4 to 11 wavelengths at the highest
    f = top * rng.uniform(.15, 1., int(rng.integers(2, 5)))
    f[rng.integers(len(f))] = top
    if rng.random() < .3:
        f = np.append(f, f[0])
    f = f[rng.permutation(len(f))]
    coated = rng.random() < .4
    skin = rng.integers(0, 3, part.max() + 1)[part] if coated else None
    Z = rng.uniform(0., 1.5, (2, len(f))) + 1j * rng.uniform(-1., 1., (2, len(f))) if coated else None
    v = rng.normal(size=(3, 3))
    looks = v / np.linalg.norm(v, axis=1)[:, None]
    limit = [None, None, 2, 3, 6][rng.integers(5)]
    limit = 1 if 'edges' in sys.argv else limit
    b = MeshBody(MeshShape(t, skin=skin) if coated else MeshShape(t), bounces=limit)
    if values:
        one = b.fields(looks, f[:1], impedance=None if Z is None else Z[:, :1], workers=1)
        print(f'{kind}{done}', hashlib.sha1(np.ascontiguousarray(one).tobytes()).hexdigest(), flush=True)
        done += 1
        continue
    together = b.fields(looks, f, impedance=Z, workers=int(rng.integers(1, 3)) if done % 10 == 0 else 1)
    left = b.left_over.copy()
    alone, lefts = [], []
    for i, g in enumerate(f):
        alone.append(b.fields(looks, [g], impedance=None if Z is None else Z[:, i:i + 1], workers=1)[:, 0])
        lefts.append(b.left_over.copy())
    alone = np.stack(alone, 1)
    peak = abs(alone).max(axis=(0, 2), keepdims=True)
    off = (abs(together - alone) / peak).max()
    first = MeshBody(b.shape, bounces=1).fields(looks, f, impedance=Z, workers=1)
    share.append((abs(alone - first)[..., :2] > .05 * abs(alone)[..., :2]).mean())
    worst = max(worst, off)
    kinds[kind] = kinds.get(kind, 0) + 1
    if not np.allclose(left, np.max(lefts, axis=0), rtol=1e-9, atol=1e-12):
        told_wrong += 1
    if off > 1e-9:
        level = lambda x: 10 * np.log10(4 * np.pi * abs(x[..., :2]) ** 2 + 1e-30)
        d = abs(level(together) - level(alone))[level(alone) > level(alone).max() - 40]
        wrong.append((kind, done, off, d.max()))
        if show:
            print(f'  {kind} {done}: {off:.1e} of the peak, {d.max():.2f} dB within 40 dB of it, {(d > 1).sum()} of {d.size} over 1 dB; {len(f)} frequencies, {"coated" if coated else "bare"}, bounces {limit}', flush=True)
    done += 1
if not values:
    print(f'{tree.rsplit("/", 1)[-1]}, seed {seed}: {done} bodies ({", ".join(f"{k} {n}" for k, n in sorted(kinds.items()))}), bounces change {100 * np.mean(share):.0f}% of the levels: {len(wrong)} bodies with a frequency that is not the same alone and with others, worst {worst:.1e} of the peak'
          + (f', {max(w[3] for w in wrong):.1f} dB within 40 dB of the peak' if wrong else '') + f'; the share of rays that go on wrong in {told_wrong}')
