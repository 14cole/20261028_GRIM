"""Layers on metal of kinds that contacts.py and the author's layers.py leave out: does the change refuse, or solve with linear elements only,
a body that the first checkout solves?

    more_layers.py MAIN CHANGED ... [SEED [BODIES_PER_KIND [KIND,KIND]]]

Two layers on top of each other, two tiles side by side, a layer whose ends taper off, a groove filled with absorber, a layer on a surface with
an impedance, a jump of the impedance at the layer's end, tapered impedances below and beside a layer, a half-coated cylinder, layers of a
hundredth of a wavelength and less, layers of negative permittivity, a jump of the impedance below a layer, two dielectric blocks without metal. Sizes, materials and frequencies are random. Certified runs in the automatic mode; where the two fields differ by more than 3e-4
of the peak, cubic elements on a mesh graded by hand tell which one is closer. About ten seconds for every kind on four cores.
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


def jump(r, w, t, d, beside='2 -20 20 0 0'):
    a, b = w * r.uniform(.2, .4), w * r.uniform(.6, .8)
    return [('2 -20 20 0 0', [(0, 0), (a, 0)]), (ON_FIRST, [(a, 0), (b, 0)]), (beside, [(b, 0), (w, 0)]), slab(w, t), (FIRST, [(a, 0), (a, d), (b, d), (b, 0)])]


def taper_beside(r, w, t, d):
    return jump(r, w, t, d, '2 -20 21 0 0')


def taper_below(r, w, t, d):
    return [(FIRST, [(0, 0), (0, d), (w, d), (w, 0)]), ('4 -20 21 1 0', [(0, 0), (w, 0)]), slab(w, t)]


def half_round(r, w, t, d):
    arc = lambda radius, first, last: [(radius * np.cos(v), radius * np.sin(v)) for v in np.linspace(first, last, 49)]
    a = w / 3
    return [(METAL, arc(a, 0, -np.pi)), (ON_FIRST, arc(a, np.pi, 0)), (FIRST, [arc(a, np.pi, 0)[0], *arc(a + d, np.pi, 0), arc(a, np.pi, 0)[-1]])]


def film(r, w, t, d):
    return [(FIRST, [(0, 0), (0, d / 15), (w, d / 15), (w, 0)]), (ON_FIRST, [(0, 0), (w, 0)]), slab(w, t)]


def negative(r, w, t, d):
    return [(FIRST, [(0, 0), (0, d), (w, d), (w, 0)]), (ON_FIRST, [(0, 0), (w, 0)]), slab(w, t)]


def jump_below(r, w, t, d):
    m = w * r.uniform(.3, .7)
    return [(FIRST, [(0, 0), (0, d), (w, d), (w, 0)]), (ON_IMPEDANCE, [(0, 0), (m, 0)]), (ON_FIRST, [(m, 0), (w, 0)]), slab(w, t)]


def blocks(r, w, t, d):
    m, h = w * r.uniform(.3, .7), t + d
    return [(FIRST, [(m, 0), (0, 0), (0, h), (m, h)]), (SECOND, [(m, h), (w, h), (w, 0), (m, 0)]), (BETWEEN, [(m, 0), (m, h)])]


KINDS = stack, tiles, tapered_ends, groove, on_impedance, jump, taper_beside, taper_below, half_round, film, negative, jump_below, blocks


def bodies(seed, each):
    found = {}
    for number, shape in enumerate(KINDS):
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
            if shape is negative:
                laws = [f'1 {-r.uniform(1.5, 10):.3g} {-r.uniform(.05, 1):.3g} 1 0']
            f, two = float(np.round(np.exp(r.uniform(np.log(.5), np.log(10))), 2)), shape in (stack, tiles, blocks)
            wave = C0 / f
            # Higher-order elements are only chosen for bodies of a few wavelengths.
            parts = shape(r, wave * r.uniform(1.5, 4), wave * r.uniform(.05, .3), wave * r.uniform(.01, .15))
            impedance = f'20 constant {r.uniform(10, 500):.0f} {r.uniform(-100, 100):.0f} 0 0\n21 linear {r.choice([.1, 1, 10])} 0 {r.uniform(50, 1000):.0f} 0'
            found[f'{shape.__name__} {i + 1}'] = parts, '\n'.join(laws if two else laws[:1]), f, impedance if shape in (on_impedance, jump, taper_beside, taper_below, jump_below) else ''
    return found


def main():
    trees, rest = [os.path.abspath(t) for t in sys.argv[1:] if os.path.isdir(t)], [t for t in sys.argv[1:] if not os.path.isdir(t)]
    seed, each = [int(v) for v in rest[:2]] + [1, 8][len(rest[:2]):]
    kinds = rest[2].split(',') if len(rest) > 2 else []
    cases, found = {name: body for name, body in bodies(seed, each).items() if not kinds or name.split()[0] in kinds}, {}

    def run(jobs, processes=max(1, 4 // len(trees))):
        """(tree, name, mode) -> record, four processes in all."""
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
    order, first, far = ('no result', 'linear', 'higher order'), trees[0], set()
    for tree in trees[1:]:
        print(f'{os.path.basename(tree)} against {os.path.basename(first)}:')
        for name in cases:
            a, b = found[first, name, 'automatic'], found[tree, name, 'automatic']
            if kind(a) != kind(b):
                print(f'   {"WORSE" if order.index(kind(b)) < order.index(kind(a)) else "better"}: {name}, {cases[name][1:3]}: {kind(b)} instead of {kind(a)}'
                      f' ({b.get("failed", "")[:70] or "condition %.1e, %d unknowns" % (b["condition"], b["n"])}; before: {a.get("failed", "")[:70] or "%.1e, %d" % (a["condition"], a["n"])})')
            if 'failed' not in a and 'failed' not in b and away(field(tree, name), field(first, name)) > 3e-4 and not name.startswith('taper'):
                far.add(name)
        both = [n for n in cases if all('failed' not in found[t, n, 'automatic'] for t in (first, tree))]
        rise = {n: found[tree, n, 'automatic']['condition'] / found[first, n, 'automatic']['condition'] for n in both}
        size = [found[tree, n, 'automatic']['n'] / found[first, n, 'automatic']['n'] for n in both]
        top = max(rise, key=rise.get)
        print(f'   condition number: at most {rise[top]:.0f} times as high ({top}); unknowns {np.mean(size):.2f} times on average, at most {max(size):.2f}; '
              f'fields differ by at most {max(away(field(tree, n), field(first, n)) for n in both):.1e} of the peak')
    far = sorted(far)
    run([(trees[i % len(trees)], name, 'p3@10') for i, name in enumerate(far)])
    for i, name in enumerate(far):
        one = found[trees[i % len(trees)], name, 'p3@10']
        true = None if 'failed' in one else np.array(one['fields']) @ [1, 1j]
        print(f'   {name}: ' + (f'no reference: {one["failed"][:80]}' if true is None else 'error ' + ', '.join(
            f'{os.path.basename(t)} ' + ('-' if 'failed' in found[t, name, 'automatic'] else f'{away(field(t, name), true):.1e}') for t in trees)))


def text(parts, dielectric):
    """As contacts.text, with the impedance in front of the materials."""
    dielectric, _, impedance = dielectric.partition('|')
    return original(parts, dielectric).replace('IBCS_Resistances:\n', 'IBCS_Resistances:\n' + (impedance + '\n' if impedance else ''))


if __name__ == '__main__':
    if sys.argv[1] == '--worker':
        original, contacts.text = contacts.text, text
        by_hand, contacts.by_hand = contacts.by_hand, lambda parts, dielectric, *how: by_hand(parts, dielectric.partition('|')[0], *how)
        contacts.CASES = {name: (parts, laws + ('|' + impedance if impedance else ''), f)
                          for name, (parts, laws, f, impedance) in bodies(int(sys.argv[2]), int(sys.argv[3])).items()}
        contacts.worker()
    else:
        main()
