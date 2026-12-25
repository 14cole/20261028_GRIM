"""UPD-082: bodies with closed regions get the reversed potential from the first solve. Are the results as good as before, and is none lost?

    at_once.py CHECKOUT OLD_CHECKOUT [PART,PART] [SEED] [PROCESSES]

small      layered cylinders of 0.1 to 1 wavelength radius, one to three layers, with metal, air or nothing inside, against Mie's series with 30 digits
round      the same with 1 to 4 wavelengths
shapes     boxes, ogives, L-shapes, stars and wedges with walls, foam and metal inside, against cubic elements on a finer mesh drawn by hand
resonant   lossless rings of high permittivity right beside a narrow resonance, against the same series
mistakes   radomes drawn with a mistake: the outcome must be the one of before

Every body is solved as the app does (Automatic mesh, limit 1e6), by both checkouts. Errors are relative to the peak over the angles. To look at: a result that
was there before and is refused now, one that is wrong by more than 2 percent, and an error that has grown to more than three times and more than 1e-3.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / part) for part in ('UPD-069', 'UPD-032', 'coated_bodies')]
import numpy as np
import second_solve as base

ANGLES, C0 = base.ANGLES, base.C0


def small_bodies(count, seed):
    rng, found = np.random.default_rng(seed), []
    while len(found) < count:
        r, layers, wave = C0 / 10 * 10 ** rng.uniform(-1, 0), [], C0 / 10
        loss = lambda: 0. if rng.random() < .4 else 10 ** rng.uniform(-4, .3)
        for _ in range(rng.integers(1, 4)):
            layers.append((r, complex(rng.uniform(1.05, 9)) * (1 - 1j * loss()), 1 if rng.random() < .7 else rng.uniform(1, 3) * (1 - 1j * loss())))
            r *= 1 - rng.choice([.03, .1, .3, .5])
        if rng.random() < .5:
            layers.append((r, 1, 1)); r *= rng.uniform(.2, .8)
        core = r if rng.random() < .6 else 0.
        if core or len(layers) > 1:
            fastest = max(abs(np.sqrt(complex(e) * m)) for _, e, m in layers)
            found.append(dict(layers=layers, core=core, f=10., sides=max(int(np.ceil(2 * np.pi * layers[0][0] / wave * max(fastest, 1.5) * 4)), 48)))
    return found


def body(one):
    layers = [(r, complex(*e), complex(*m)) for r, e, m in one['layers']]
    return [(r, 1, 1) if (e, m) == (1, 1) else (r, e, m) for r, e, m in layers]


def worker(part, what):
    for one in json.loads(sys.stdin.read()):
        begun, said = time.time(), dict(id=one['id'])
        if 'layers' in one:
            layers = body(one)
            parts, material = base.cylinder(layers, one['core'], one['sides'])
        else:
            parts, material = one['parts'], one['material']
        if what == 'truth':
            try:
                if 'layers' in one:
                    field = 4 * base.exact(layers, one['core'], one['f'])[:, None] * np.ones(len(ANGLES))
                else:
                    field = base.fine(parts, material, one['f'], False)[0]
            except Exception as failed:
                field, said['failed'] = None, ' '.join(str(failed).split())[:200]
        else:
            field, said['app'] = base.app(parts, material, one['f'], 1e6)
        said.update(field=None if field is None else [np.real(field).tolist(), np.imag(field).tolist()], s=time.time() - begun)
        print('ONE ' + json.dumps(said), flush=True)


def campaign(new, old, part, jobs, processes):
    """What the new and the old checkout say about each body, and the truth."""
    plain = lambda v: [complex(v).real, complex(v).imag]
    for i, one in enumerate(jobs):
        one['id'] = i
        if 'layers' in one:
            one['layers'] = [[r, plain(e), plain(m)] for r, e, m in one['layers']]
    waiting = [(which, root, what, jobs[k::processes]) for which, root, what in (('new', new, 'app'), ('old', old, 'app'), ('truth', old, 'truth')) for k in range(processes) if not (which == 'truth' and part == 'mistakes')]
    running, found = [], dict(new={}, old={}, truth={})
    while waiting or running:
        while waiting and len(running) < processes:
            which, root, what, some = waiting.pop(0)
            env = dict(os.environ, PYTHONPATH=os.pathsep.join((root, os.path.join(root, 'tools', 'GHOST'))), GHOST_2D_COATING_POTENTIAL='')
            w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker', part, what], env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            w.stdin.write(json.dumps(some)), w.stdin.close()
            running.append((w, which))
        w, which = running.pop(0)
        for line in w.stdout:
            if line.startswith('ONE '):
                said = json.loads(line[4:]); found[which][said['id']] = said
    return found


def number(said):
    return None if not said or said.get('field') is None else np.array(said['field'][0]) + 1j * np.array(said['field'][1])


def main():
    new, old = (os.path.abspath(a) for a in sys.argv[1:3])
    rest = sys.argv[3:]
    parts = rest[0].split(',') if rest else ['small', 'round', 'shapes', 'resonant', 'mistakes']
    seed, processes = int(rest[1]) if len(rest) > 1 else 21, int(rest[2]) if len(rest) > 2 else 4
    make = dict(small=lambda: small_bodies(80, seed), round=lambda: base.round_bodies(24, seed), shapes=lambda: base.shaped_bodies(20, seed), resonant=lambda: base.resonant_bodies(32, seed),
                mistakes=lambda: [dict(parts=drawn, material=material, f=10., note=name) for name, (drawn, _meant, material) in base.mistaken().items()])
    bad = 0
    for part in parts:
        begun, jobs = time.time(), make[part]()
        found, look, same, gone, came, ratios, errors, before = campaign(new, old, part, jobs, processes), [], 0, 0, 0, [], [], []
        for one in jobs:
            name = one.get('note') or f"{len(one['layers'])} layers, radius {one['layers'][0][0] / C0 * one['f']:.2f} waves, {'metal inside' if one['core'] else 'no metal'}"
            a, b, truth = (found[k].get(one['id']) for k in ('old', 'new', 'truth'))
            if not a or not b:
                look.append(f'{name}: a process stopped'); continue
            x, y, true = number(a), number(b), number(truth)
            if x is None or y is None:
                gone += x is not None; came += y is not None
                if x is not None:
                    look.append(f"{name}: had a result, now {base.shown(b['app'])}")
                if part == 'mistakes' and x is None and y is None and a['app']['refused'].split(':')[0] != b['app']['refused'].split(':')[0]:
                    look.append(f"{name}: refused before with {a['app']['refused'][:120]}, now with {b['app']['refused'][:120]}")
                if x is None and y is None and part != 'mistakes':
                    print(f"   refused by both: {name}: {b['app'].get('refused', '')[:260]}", flush=True)
                if y is None or true is None:
                    continue
            same += x is not None and np.array_equal(x, y)

            def error(field):
                turned = np.exp(1j * np.angle(np.sum(field * true.conj()))) if 'layers' in one else 1.      # the phase of the whole field is GHOST's own
                return float((np.abs(field - turned * true).max(1) / np.abs(true).max(1)).max())
            if part == 'mistakes':
                off = np.abs(x - y).max() / np.abs(x).max()
                if off > 3e-3:
                    look.append(f'{name}: {off:.1e} of the peak other than before')
                continue
            if true is None:
                look.append(f"{name}: no truth, {truth and truth.get('failed')}"); continue
            now = error(y); errors.append(now)
            if x is not None:
                then = error(x); before.append(then)
                if not np.array_equal(x, y):
                    ratios.append(now / then)
                if now > max(3 * then, 1e-3):
                    look.append(f"{name}: error {then:.1e} before, {now:.1e} now, condition {a['app']['condition']:.1e} and {b['app']['condition']:.1e}")
            if now > .02:
                look.append(f"{name}: wrong by {now:.1%}, {base.shown(b['app'])}")
        middle = lambda values: f'{np.median(values):.1e} at the median, {max(values):.1e} at most' if values else 'none'
        print(f'== {part}: {len(jobs)} bodies in {time.time() - begun:.0f} s. Refused before {sum(number(found["old"].get(o["id"])) is None for o in jobs)}, now {sum(number(found["new"].get(o["id"])) is None for o in jobs)}; '
              f'{gone} lost, {came} gained; {same} the same bit for bit')
        if part != 'mistakes':
            print(f'   errors before: {middle(before)}; now: {middle(errors)}; where the result changed ({len(ratios)}), now {np.median(ratios) if ratios else 1:.2f} times that of before at the median, {max(ratios, default=1):.1f} times at most')
        seconds = [sum(found[k][i]['app']['s'] for i in found[k] if 'app' in found[k][i]) for k in ('old', 'new')]
        print(f'   solving took {seconds[0]:.0f} s before, {seconds[1]:.0f} s now; {len(look)} to look at' + ''.join('\n      ' + line for line in look), flush=True)
        bad += len(look)
    print('ALL RIGHT' if not bad else f'{bad} TO LOOK AT')


if __name__ == '__main__':
    worker(sys.argv[2], sys.argv[3]) if sys.argv[1] == '--worker' else main()
