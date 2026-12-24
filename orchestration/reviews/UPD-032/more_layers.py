"""Layers on metal of kinds that contacts.py and the author's layers.py leave out: does the change refuse, or solve with linear elements only,
a body that the first checkout solves?

    more_layers.py MAIN CHANGED [SEED [BODIES_PER_KIND [KIND,KIND]]]

Two layers on top of each other, two tiles side by side, a layer whose ends taper off, a groove filled with absorber, a layer on a surface with
an impedance. Sizes, materials and frequencies are random. Certified runs in the automatic mode; where the two fields differ by more than 3e-4
of the peak, cubic elements on a mesh graded by hand tell which one is closer. About a minute on four cores.
"""
import collections
import json
import os
import subprocess
import sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np

import contacts
from contacts import C0, DIELECTRIC, METAL

FIRST, SECOND, BETWEEN = DIELECTRIC, '3 -20 0 2 0', '5 -20 0 1 2'
ON_FIRST, ON_SECOND, ON_IMPEDANCE = '4 -20 0 1 0', '4 -20 0 2 0', '4 -20 20 1 0'


def slab(w, t):
    return METAL, [(w, 0), (w, -t), (0, -t), (0, 0)]


def stack(r, w, t, d):
    e = d * r.uniform(.3, 2)
    return [(FIRST, [(0, 0), (0, d)]), (BETWEEN, [(w, d), (0, d)]), (FIRST, [(w, d), (w, 0)]), (SECOND, [(0, d), (0, d + e), (w, d + e), (w, d)]),
            (ON_FIRST, [(0, 0), (w, 0)]), slab(w, t)]


def tiles(r, w, t, d):
    m = w * r.uniform(.3, .7)
    return [(FIRST, [(0, 0), (0, d), (m, d)]), (SECOND, [(m, d), (w, d), (w, 0)]), (BETWEEN, [(m, 0), (m, d)]), (ON_FIRST, [(0, 0), (m, 0)]),
            (ON_SECOND, [(m, 0), (w, 0)]), slab(w, t)]


def tapered_ends(r, w, t, d):
    a, b, run = .15 * w, .85 * w, min(d / np.tan(np.radians(r.uniform(8, 45))), .3 * w)
    return [(METAL, [(b, 0), (w, 0), (w, -t), (0, -t), (0, 0), (a, 0)]), (ON_FIRST, [(a, 0), (b, 0)]), (FIRST, [(a, 0), (a + run, d), (b - run, d), (b, 0)])]


def groove(r, w, t, d):
    a, b, t = w * r.uniform(.2, .4), w * r.uniform(.6, .8), t + d
    return [(METAL, [(b, 0), (w, 0), (w, -t), (0, -t), (0, 0), (a, 0)]), (ON_FIRST, [(a, 0), (a, -d), (b, -d), (b, 0)]), (FIRST, [(a, 0), (b, 0)])]


def on_impedance(r, w, t, d):
    return [(FIRST, [(0, 0), (0, d), (w, d), (w, 0)]), (ON_IMPEDANCE, [(0, 0), (w, 0)]), slab(w, t)]


def bodies(seed, each):
    found = {}
    for number, shape in enumerate((stack, tiles, tapered_ends, groove, on_impedance)):
        r = np.random.default_rng([seed, number])
        for i in range(each):
            laws, index = [], []
            for flag in (1, 2):
                while True:
                    eps, mu = np.exp(r.uniform(0, np.log(30))), np.exp(r.uniform(0, np.log(12))) if r.random() < .6 else 1.
                    if 1.2 < (eps * mu) ** .5 < 7:
                        break
                laws.append(f'{flag} {eps:.3g} {-eps * r.uniform(0, .5):.3g} {mu:.3g} {-mu * r.uniform(0, 1.) if mu > 1 else 0:.3g}')
                index.append((eps * mu) ** .5)
            f, two = float(np.round(np.exp(r.uniform(np.log(.5), np.log(10))), 2)), shape in (stack, tiles)
            wave = C0 / f
            # Higher-order elements are only chosen for bodies of a few wavelengths.
            parts = shape(r, wave * r.uniform(1.5, 4), wave * r.uniform(.05, .3), wave * r.uniform(.01, .15))
            impedance = f'20 constant {r.uniform(10, 500):.0f} {r.uniform(-100, 100):.0f} 0 0'
            found[f'{shape.__name__} {i + 1}'] = parts, '\n'.join(laws if two else laws[:1]), f, impedance if shape is on_impedance else ''
    return found


def main():
    trees = [os.path.abspath(t) for t in sys.argv[1:3]]
    seed, each = [int(v) for v in sys.argv[3:5]] + [1, 8][len(sys.argv[3:5]):]
    kinds = sys.argv[5].split(',') if len(sys.argv) > 5 else ['']
    cases, found = {name: body for name, body in bodies(seed, each).items() if name.startswith(tuple(kinds))}, {}

    def run(jobs, processes=2):
        """(tree, name, mode) -> record, two processes for each checkout."""
        running = []
        for tree in trees:
            env = dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST'))))
            for i in range(processes):
                w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker', str(seed), str(each)], env=env, text=True,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
                w.stdin.write(json.dumps([j[1:] for j in jobs if j[0] == tree][i::processes])), w.stdin.close()
                running.append((tree, w))
        for tree, w in running:
            for one in (json.loads(line[4:]) for line in w.stdout if line.startswith('ONE ')):
                found[tree, one['name'], one['mode']] = one
    run([(tree, name, 'automatic') for tree in trees for name in cases])
    kind = lambda one: 'no result' if 'failed' in one else 'higher order' if one['higher'] else 'linear'
    field = lambda tree, name, mode='automatic': np.array(found[tree, name, mode]['fields']) @ [1, 1j]
    away = lambda a, b: np.abs(a - b).max() / np.abs(b).max()
    for tree in trees:
        ones = {name: found[tree, name, 'automatic'] for name in cases}
        solved = {name: one['condition'] for name, one in ones.items() if 'failed' not in one}
        worst = max(solved, key=solved.get)
        print(f'{os.path.basename(tree)}: {dict(collections.Counter(map(kind, ones.values())))}, highest condition number {solved[worst]:.1e} ({worst})')
    order, first, last, far = ('no result', 'linear', 'higher order'), trees[0], trees[-1], []
    for name in cases:
        a, b = found[first, name, 'automatic'], found[last, name, 'automatic']
        if kind(a) != kind(b):
            print(f'   {"WORSE" if order.index(kind(b)) < order.index(kind(a)) else "better"}: {name}, {cases[name][1:3]}: {kind(b)} instead of {kind(a)}'
                  f' ({b.get("failed", "")[:90] or "condition %.1e, %d unknowns" % (b["condition"], b["n"])}; before: {a.get("failed", "")[:90] or "%.1e, %d" % (a["condition"], a["n"])})')
        if 'failed' not in a and 'failed' not in b and away(field(last, name), field(first, name)) > 3e-4 and not cases[name][3]:
            far.append(name)
    both = [n for n in cases if all('failed' not in found[t, n, 'automatic'] for t in trees)]
    rise = {n: found[last, n, 'automatic']['condition'] / found[first, n, 'automatic']['condition'] for n in both}
    size = [found[last, n, 'automatic']['n'] / found[first, n, 'automatic']['n'] for n in both]
    top = max(rise, key=rise.get)
    print(f'condition number: at most {rise[top]:.0f} times as high ({top}); unknowns {np.mean(size):.2f} times on average, at most {max(size):.2f}')
    print(f'fields differ by at most {max(away(field(last, n), field(first, n)) for n in both):.1e} of the peak, by more than 3e-4 on {len(far)} bodies')
    run([(first, name, 'p3@10') for name in far[::2]] + [(last, name, 'p3@10') for name in far[1::2]])
    for i, name in enumerate(far):
        one = found[(first, last)[i % 2], name, 'p3@10']
        if 'failed' in one:
            print(f'   {name}: no reference: {one["failed"][:80]}')
            continue
        true = np.array(one['fields']) @ [1, 1j]
        print(f'   {name}: error {away(field(first, name), true):.1e} -> {away(field(last, name), true):.1e}, {kind(found[last, name, "automatic"])}')


def text(parts, dielectric):
    """As contacts.text, with the impedance in front of the materials."""
    dielectric, _, impedance = dielectric.partition('|')
    return original(parts, dielectric).replace('IBCS_Resistances:\n', 'IBCS_Resistances:\n' + (impedance + '\n' if impedance else ''))


if __name__ == '__main__':
    if sys.argv[1] == '--worker':
        original, contacts.text = contacts.text, text
        contacts.CASES = {name: (parts, laws + ('|' + impedance if impedance else ''), f)
                          for name, (parts, laws, f, impedance) in bodies(int(sys.argv[2]), int(sys.argv[3])).items()}
        contacts.worker()
    else:
        main()
