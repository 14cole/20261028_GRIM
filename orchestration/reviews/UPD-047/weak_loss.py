"""Weakly absorbing coatings: is the `core` potential, which the second solve uses, as right there as the usual one?

    weak_loss.py CHECKOUT [COUNT [SEED]]

Coated metal cylinders with loss tangents of 1e-7 to 3e-2 and an index of 1.2 to 11, each solved twice as the app does: with the settings of
the app, and with `GHOST_2D_COATING_POTENTIAL=core` for all. The truth is the exact series of exact_cylinders.py. An old pull request of the
retired board (74) wanted to leave `core` out of such coatings. About four seconds per body.
"""
import json
import os
import subprocess
import sys

import numpy as np

import exact_cylinders as cylinders


def bodies(count, seed):
    rng, out = np.random.default_rng([seed, 47]), []
    while len(out) < count:
        k0a, d = float(rng.choice([.5, 1., 1.8, 3.])), float(10 ** rng.uniform(-1.9, -.5))
        n, share = 10 ** rng.uniform(np.log10(1.2), np.log10(11)), rng.choice([0., .3, .5, .8, 1.])
        eps, mu = (n ** (2 * s) * (1 - 1j * 10 ** rng.uniform(-7, -1.5)) for s in (1 - share, share))
        if k0a * n < 26:
            out.append(dict(m=-1, away=None, k0a=k0a, d=d, material=[eps.real, eps.imag, mu.real, mu.imag]))
    return out


def main():
    tree, numbers = os.path.abspath(sys.argv[1]), [int(v) for v in sys.argv[2:]]
    count, seed = numbers + [48, 1][len(numbers):]
    jobs, running, found = bodies(count, seed), [], {}
    for mode in ('standard', 'core'):
        env = dict(os.environ, PYTHONPATH=os.pathsep.join((tree, os.path.join(tree, 'tools', 'GHOST'))), GHOST_2D_COATING_POTENTIAL=mode)
        for part in range(2):
            w = subprocess.Popen([sys.executable, '-W', 'ignore', cylinders.__file__, '--worker'], env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            w.stdin.write(json.dumps(jobs[part::2])), w.stdin.close()
            running.append((mode, w))
    for mode, w in running:
        for line in w.stdout:
            if line.startswith('ONE '):
                one = json.loads(line[4:])
                found[mode, json.dumps([one['k0a'], one['d'], one['material']])] = one
    ratio = [complex(*v) / complex(*t) for r in found.values() if 'field' in r for pol, t in zip(r['field'], r['true']) for v in pol]
    constant = complex(np.median(np.real(ratio)), np.median(np.imag(ratio)))
    rows = []
    for key in {k for _, k in found}:
        errors = []
        for mode in ('standard', 'core'):
            r = found[mode, key]
            true = np.array(r['true']) @ [1, 1j] * constant
            errors.append(float((np.abs(np.array(r['field']) @ [1, 1j] - true[:, None]).max(1) / np.abs(true)).max()) if 'field' in r else None)
        rows.append((errors, found['standard', key], found['core', key]))
    say = lambda error, r: f'refused ({r["refused"][:60]})' if error is None else f'{error:.1e}, condition {r["condition"]:.0e}' + (', second solve' if r['second'] else '')
    for (a, b), r, s in sorted(rows, key=lambda row: -(row[0][1] or 9)):
        e, m = complex(*r['material'][:2]), complex(*r['material'][2:])
        print(f'   eps {e:.4g} mu {m:.4g}, {r["d"]:.3f} a thick, k0a {r["k0a"]:g} | as the app {say(a, r)} | core {say(b, s)}')
    both = [errors for errors, *_ in rows if None not in errors]
    print(f'{len(rows)} of {count} bodies; refused: as the app {sum(e[0] is None for e, *_ in rows)}, core {sum(e[1] is None for e, *_ in rows)}')
    print(f'largest error where both give a result: as the app {max(a for a, _ in both):.1e}, core {max(b for _, b in both):.1e}; '
          f'core more than twice as far off, and more than 1e-3: {sum(b > max(2 * a, 1e-3) for a, b in both)}; '
          f'only core gives a result: largest error {max([e[1] for e, *_ in rows if e[0] is None and e[1] is not None], default=0):.1e}')


if __name__ == '__main__':
    main()
