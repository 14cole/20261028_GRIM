"""UPD-071: the far field of the fast multipole method (FMM) alone, cluster pair by cluster pair, against the exact Green function.

    far_field.py CHECKOUT [SEED [SCENES [KIND,KIND]]]

Points on random curves take the place of the elements, so that hundreds of scenes take a minute or two on four cores. Tree, orders, scales, transfers
between the levels and translations are those of the checkout. Kinds: twins (two or three equal cylinders in a row, .6 to 3 radii apart), pair (two different
shapes), swarm (three to eight), single. Size of a scene: .7 to 60 wavelengths, three in ten with losses. Printed: the largest error of any translation,
relative to the largest value of its block (the method aims at 1e-12), and how many modes all clusters have together.
"""
import json
import os
import subprocess
import sys
import time

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from scipy import special
from scipy.fft import next_fast_len

LIMIT = 1e-11


def turned(points, angle, x, y):
    c, s = np.cos(angle), np.sin(angle)
    return points @ np.array([[c, s], [-s, c]]) + [x, y]


def along(corners, n):
    corners = np.asarray(corners, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(corners, axis=0), axis=1))])
    t = (np.arange(n) + .5) / n * s[-1]
    return np.stack([np.interp(t, s, corners[:, 0]), np.interp(t, s, corners[:, 1])], 1)


def shape(r, x, y, size, n):
    kind, h, half = r.choice(['ring', 'ellipse', 'box', 'plate', 'open box', 'arc', 'graded']), size * r.uniform(.05, .5), size / 2
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    points = {'ring': lambda: half * np.stack([np.cos(t), np.sin(t)], 1),
              'ellipse': lambda: half * np.stack([np.cos(t), r.uniform(.1, 1) * np.sin(t)], 1),
              'box': lambda: along([(-half, -h), (half, -h), (half, h), (-half, h), (-half, -h)], n),
              'plate': lambda: along([(-half, 0), (half, 0)], n),
              'open box': lambda: along([(half, h), (-half, h), (-half, -h), (half, -h)], n),
              'arc': lambda: half * np.stack([np.cos(t * r.uniform(.1, .95)), np.sin(t * r.uniform(.1, .95))], 1),
              'graded': lambda: np.stack([((t / 6.3) ** r.uniform(1.5, 6) - .5) * size, h * np.sin(t / 2)], 1)}[kind]()
    return turned(points, r.uniform(0, 6.3), x, y), kind


def scene(r, kind):
    if kind == 'twins':
        gap, n, count = r.uniform(.6, 3.), int(r.integers(128, 700)), int(r.integers(2, 4))
        t = np.arange(n) * 2 * np.pi / n
        ring = np.stack([np.cos(t), np.sin(t)], 1)
        return np.concatenate([turned(ring, r.uniform(0, 6.3), i * (2 + gap), 0) for i in range(count)]), f'{count} cylinders {gap:.2f} radii apart'
    if kind == 'pair':
        small, gap, n, way = np.exp(r.uniform(np.log(.2), 0)), r.uniform(.05, 3.), int(r.integers(128, 700)), r.uniform(0, 6.3)
        (p, one), (q, two) = shape(r, 0, 0, 2., n), shape(r, 0, 0, 2 * small, max(32, int(n * small ** r.uniform(0, 1))))
        way = np.array([np.cos(way), np.sin(way)])
        return np.concatenate([p, q + way * (np.max(p @ way) - np.min(q @ way) + gap)]), f'{one} and {two} of {small:.2f} the size, {gap:.2f} radii apart'
    if kind == 'swarm':
        parts = [shape(r, *r.uniform(-4, 4, 2), np.exp(r.uniform(np.log(.2), np.log(3))), int(r.integers(40, 400))) for _ in range(r.integers(3, 9))]
        return np.concatenate([p for p, _ in parts]), ', '.join(name for _, name in parts)
    return shape(r, 0, 0, 2., int(r.integers(256, 1500)))


def product(block, x):
    """What ../../tools/GHOST/ghost_backend/fmm/passes.py does with one block."""
    if not block.spectral:
        return block.dense() @ x
    n = next_fast_len(sum(block.shape) - 1)
    return block.received(block.radiated(x.astype(complex), n), n)


def worker(root, seed, kind):
    sys.path.insert(0, os.path.join(root, 'tools', 'GHOST'))
    from ghost_backend.fmm.expansions import Expansions
    from ghost_backend.fmm.tree import tree_of
    for number in json.loads(sys.stdin.read()):
        r = np.random.default_rng([seed, number])
        xy, name = scene(r, kind)
        size = np.exp(r.uniform(np.log(.7), np.log(60.)))
        k = 2 * np.pi * size / np.ptp(xy, axis=0).max() * (1 if r.random() < .7 else 1 - .02j)
        step = np.linalg.norm(np.diff(xy, axis=0), axis=1)
        tree, _ = tree_of(xy, np.minimum(np.r_[step, step[-1]], np.r_[step[0], step]) / 2)
        if not np.isfinite(tree.reach).any():
            continue
        found, points, maps, kept = Expansions(tree, [k]), xy[tree.order], ({}, {}), ({}, {})
        with np.errstate(all='ignore'):
            for side in (0, 1):         # tests, sources
                transfer = {}
                for c in found.clusters:
                    if tree.left[c] < 0 and c in found.states[0][side]:
                        e = kept[side][c] = found.states[0][side][c]
                        d, n = points[tree.start[c]:tree.stop[c]] - tree.center[c], np.arange(-e.p, e.p + 1)[:, None]
                        value = special.jv(abs(n), (k if np.imag(k) else np.real(k)) * np.hypot(*d.T)) * np.exp((-1j if side else 1j) * n * np.arctan2(d[:, 1], d[:, 0]))
                        maps[side][c] = np.where((n < 0) & (n % 2 != 0), -1, 1) * value / e.scale[:, None]
                found.merges(0, side, kept[side], transfer, lambda block: block)
                for c in found.clusters:
                    if c in transfer:
                        children = [q for q in (tree.left[c], tree.right[c]) if q in maps[side]]
                        maps[side][c] = np.concatenate([product(part, maps[side][q]) for part, q in zip(transfer[c].parts, children)], 1)
            pairs, worst = [(a, list(partners)) for a, partners in tree.far.items()], 0.
            for (a, partners), row in zip(pairs, found.translations(0, kept, pairs)):
                for b, part in zip(partners, row.parts):
                    x, y = points[tree.start[a]:tree.stop[a]], points[tree.start[b]:tree.stop[b]]
                    exact = .25j * special.hankel2(0, k * np.hypot(x[:, 0, None] - y[:, 0], x[:, 1, None] - y[:, 1]))
                    error = np.max(abs(maps[0][a].T @ product(part, maps[1][b]) - exact)) / np.max(abs(exact))
                    worst = max(worst, float(error)) if np.isfinite(error) else 1e300
        states = [e for side in (0, 1) for e in found.states[0][side].values()]
        print('ONE ' + json.dumps(dict(number=number, name=name, points=len(xy), size=float(size), lossy=bool(np.imag(k)), error=worst, order=int(max(e.p for e in states)),
                                       modes=int(sum(len(e) for e in states)))), flush=True)


def main():
    root, rest = os.path.abspath(sys.argv[1]), sys.argv[2:]
    seed, count = int(rest[0]) if rest else 1, int(rest[1]) if len(rest) > 1 else 120
    good, started = True, time.time()
    for kind in rest[2].split(',') if len(rest) > 2 else ('twins', 'pair', 'swarm', 'single'):
        running, all_of = [], []
        for i in range(4):
            w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker', root, str(seed), kind], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            w.stdin.write(json.dumps(list(range(count))[i::4])), w.stdin.close()
            running.append(w)
        for w in running:
            all_of += [json.loads(line[4:]) for line in w.stdout if line.startswith('ONE ')]
            w.wait()
        wrong = sorted((o for o in all_of if o['error'] > LIMIT), key=lambda o: -o['error'])
        good &= not wrong
        print(f'{"right" if not wrong else "WRONG"} {kind}: {len(all_of)} scenes, {len(wrong)} with an error above {LIMIT:.0e}; largest error {max(o["error"] for o in all_of):.0e}; '
              f'highest order {max(o["order"] for o in all_of)}, {sum(o["modes"] for o in all_of) / 1e6:.2f} million modes')
        for o in wrong[:4]:
            print(f'         {o["error"]:.0e}: {o["name"]}; {o["size"]:.1f} wavelengths{", losses" if o["lossy"] else ""}, {o["points"]} points, orders to {o["order"]} (number {o["number"]})')
    print(('ALL RIGHT' if good else 'LOOK AGAIN') + f', {time.time() - started:.0f} s')
    sys.exit(not good)


if __name__ == '__main__':
    worker(sys.argv[2], int(sys.argv[3]), sys.argv[4]) if sys.argv[1] == '--worker' else main()
