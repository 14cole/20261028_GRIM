"""The FMM study's `direct` version against GHOST's Dense solver, on bodies that its author didn't pick.

    other_bodies.py CHECKOUT [SEED [BODIES_PER_KIND [KIND,KIND]]]

Both solve the same mesh. Reported: fields that differ by more than 1e-9 of the peak, systems that the FMM handed over to
GHOST's own operator, and errors of one that the other doesn't have.
"""
import collections
import json
import os
import subprocess
import sys
import time
import warnings

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'UPD-032'))
import numpy as np
import contacts
import more_layers
from contacts import C0, METAL

ANGLES = list(np.arange(0., 360., 5.))
GLASS, WATER, SALT, IRON, FOAM = '1 4.0 -0.05 1 0', '1 78.0 -10.0 1 0', '1 4.0 -500.0 1 0', '1 11.0 -0.5 2.0 -1.6', '1 1.02 0 1 0'
OUTLINE, INSIDE = '3 -20 0 1 0', '5 -20 0 1 2'


def circle(radius, x=0., y=0., n=64, turn=0., squeeze=1.):
    t = np.linspace(0, -2 * np.pi, n + 1)
    a, b = radius * np.cos(t), squeeze * radius * np.sin(t)
    points = np.stack([x + a * np.cos(turn) - b * np.sin(turn), y + a * np.sin(turn) + b * np.cos(turn)], 1)
    points[-1] = points[0]
    return [tuple(p) for p in points]


def box(x, y, w, h):
    return [(x, y), (x, y + h), (x + w, y + h), (x + w, y), (x, y)]


def close_pair(r, w):
    """Two bodies with a gap of 1e-4 to 1e-1 wavelengths."""
    a, b, gap = w * r.uniform(.3, 1.5), w * r.uniform(.3, 1.5), w * 10 ** r.uniform(-4, -1)
    kinds = [METAL, OUTLINE] if r.random() < .5 else [METAL, METAL]
    return [(kinds[0], circle(a)), (kinds[1], circle(b, a + b + gap))], GLASS


def close_plates(r, w):
    t, gap = w * r.uniform(.05, .3), w * 10 ** r.uniform(-3, -1)
    return [(METAL, box(0, 0, 3 * w, t)), (METAL, box(w * r.uniform(-1, 1), t + gap, 2 * w, t))], GLASS


def swarm(r, w):
    """Many small cylinders of all sizes, spread widely."""
    found = []
    while len(found) < 24:
        radius, x, y = w * 10 ** r.uniform(-1.6, -.3), *(w * r.uniform(-12, 12, 2))
        if all(np.hypot(x - a, y - b) > radius + c + .02 * w for a, b, c in found):
            found.append((x, y, radius))
    return [(METAL if r.random() < .5 else OUTLINE, circle(c, a, b, 24)) for a, b, c in found], IRON


def shell(r, w):
    """A thin dielectric or metal shell around air or a core."""
    a, t = w * r.uniform(.5, 1.5), w * 10 ** r.uniform(-2, -.7)
    inner = [(p[0], p[1]) for p in circle(a - t)][::-1]
    parts = [(OUTLINE, circle(a)), (OUTLINE, inner)]
    if r.random() < .5:
        parts.append((METAL, circle(.5 * (a - t))))
    return parts, GLASS


def nested(r, w):
    a = w * r.uniform(.6, 1.2)
    return [(OUTLINE, circle(a)), (INSIDE, circle(a * r.uniform(.3, .8), squeeze=r.uniform(.4, 1)))], '1 3.0 -0.1 1 0\n2 8.0 -0.3 2.0 -0.4'


def cavity(r, w):
    """A deep open cavity with thin walls."""
    d, h, t = w * r.uniform(3, 6), w * r.uniform(.6, 1.6), w * r.uniform(.05, .15)
    return [(METAL, [(0, 0), (0, h + 2 * t), (d, h + 2 * t), (d, h + t), (t, h + t), (t, t), (d, t), (d, 0), (0, 0)])], GLASS


def needle(r, w):
    return [(METAL, circle(w * r.uniform(8, 16), n=160, squeeze=10 ** r.uniform(-2.3, -1), turn=r.uniform(0, 3)))], GLASS


def contrast(r, w):
    """Very dense or very lossy material; the waves inside are up to nine times as short."""
    law, a = (WATER, w * r.uniform(.1, .3)) if r.random() < .5 else (SALT, w * r.uniform(.05, .2))
    return [(OUTLINE, circle(a, squeeze=r.uniform(.3, 1)))], law


def foam(r, w):
    return [(OUTLINE, circle(w * r.uniform(1, 3), squeeze=r.uniform(.3, 1)))], FOAM


def far_away(r, w):
    """A body a long way from the origin of the drawing."""
    x, y = w * 10 ** r.uniform(2, 4) * np.array([np.cos(1.), np.sin(1.)])
    return [(METAL, circle(w * r.uniform(.5, 1.5), x, y)), (OUTLINE, box(x + 2 * w, y, w, .5 * w))], GLASS


def sheet(r, w):
    return [('1 -20 20 0 0', [(0, 0), (w * r.uniform(1, 4), w * r.uniform(-1, 1))]), (METAL, circle(.5 * w, -w))], GLASS + '|20 constant 200 -50 0 0'


def law(r, index=20):
    """A random impedance: constant, or varying along the part."""
    a, b = (10 ** r.uniform(0, 3.2) * np.exp(1j * r.uniform(-1.4, 1.4)) for _ in range(2))
    kind = ('constant', 'linear', 'cosine', 'exp')[r.integers(4)]
    a, b = (abs(a) + 1, abs(b) + 1) if kind == 'exp' else (a, b)          # a geometric taper stays real here
    return f'{index} {kind} {a.real:.6g} {a.imag:.6g} {b.real:.6g} {b.imag:.6g}' if kind != 'constant' else f'{index} constant {a.real:.6g} {a.imag:.6g} 0 0'


def bow(r, w, length, x=0., y=0., n=24):
    """A curved open line that starts at (x, y)."""
    s, turn, bend = np.linspace(0, 1, n), r.uniform(0, 2 * np.pi), r.uniform(-.4, .4)
    along, across = length * w * s, length * w * bend * s * (1 - s)
    return [(x + a * np.cos(turn) - b * np.sin(turn), y + a * np.sin(turn) + b * np.cos(turn)) for a, b in zip(along, across)]


def cards(r, w):
    """One to four cards of varying impedance, apart from each other or crossing over at a distance."""
    count = r.integers(1, 5)
    return [(f'1 -20 {20 + i} 0 0', bow(r, w, 10 ** r.uniform(-.5, .8), 3 * i * w, 0)) for i in range(count)], GLASS + '|' + '\n'.join(law(r, 20 + i) for i in range(count))


def film(r, w):
    """A sheet given by a material and a thickness."""
    return [('1 -20 20 0 0', bow(r, w, 10 ** r.uniform(-.3, .8))), (METAL, circle(.5 * w, 0, 8 * w))][:r.integers(1, 3)], GLASS + f'|20 thin_dielectric {w * 10 ** r.uniform(-3, -1.5):.6g} 1'


def touching_card(r, w):
    """A card that starts on a block of glass. (GHOST itself refuses open metal, and cards that start on metal, in one polarization.)"""
    a, b = w * r.uniform(.5, 2, 2)
    card = [(a, b), (a + w * r.uniform(.3, 3), b + w * r.uniform(0, 2))]
    return [(OUTLINE, box(0, 0, a, b)), ('1 -20 20 0 0', card)], GLASS + '|' + law(r)


def skins(r, w):
    """A closed body, every side with another impedance."""
    a, b = w * r.uniform(.4, 3, 2)
    corners = box(0, 0, a, b)
    return [((METAL if r.random() < .25 else f'2 -20 {20 + i} 0 0'), [corners[i], corners[i + 1]]) for i in range(4)], GLASS + '|' + '\n'.join(law(r, 20 + i) for i in range(4))


KINDS = close_pair, close_plates, swarm, shell, nested, cavity, needle, contrast, foam, far_away, sheet, cards, film, touching_card, skins


def bodies(seed, each):
    """name -> (parts, materials, GHz)"""
    found = {}
    for number, shape in enumerate(KINDS):
        r = np.random.default_rng([seed, 100 + number])
        for i in range(each):
            f = float(np.round(np.exp(r.uniform(np.log(.5), np.log(10))), 2))
            parts, laws = shape(r, C0 / f)
            found[f'{shape.__name__} {i + 1}'] = parts, laws, f
    for name, (parts, laws, f, impedance) in more_layers.bodies(seed, max(1, each // 2)).items():
        found['layer: ' + name] = parts, laws + ('|' + impedance if impedance else ''), f
    return found


def text(parts, laws):
    laws, _, impedance = laws.partition('|')
    return contacts.text(parts, laws).replace('IBCS_Resistances:\n', 'IBCS_Resistances:\n' + (impedance + '\n' if impedance else ''))


def worker(seed, each):
    root = os.environ['STUDY']
    sys.path[:0] = [root, os.path.join(root, 'tools', 'GHOST'), os.path.join(root, 'tools', 'GHOST', 'studies', 'fmm_backend')]
    import backend
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    os.environ.update(GHOST_2D_MIRROR_LU='0', GHOST_HMATRIX_MIN_UNKNOWNS='1')
    cases = bodies(seed, each)
    for name, order in json.loads(sys.stdin.read()):
        parts, laws, f = cases[name]
        one = dict(name=name, order=order)
        snapshot, fields = build_geometry_snapshot(*parse_geometry(text(parts, laws))), {}
        for method in ('dense', 'fmm'):
            options = dict(basis_order=order, mesh_strategy='global', factorization='dense' if method == 'dense' else 'compressed',
                           assembly_threads=1, blas_threads=1, rhs_compression='off')
            started = time.process_time()
            with warnings.catch_warnings(record=True) as told:
                warnings.simplefilter('always')
                try:
                    with execution_scope(options, limit_blas=True), backend.installed('direct') as events:
                        solved = solve_monostatic_rcs_2d(snapshot, [f], ANGLES, geometry_units='meters', material_base_dir='.',
                                                         strict_quality_gate=False, compute_condition_number=True)
                    meta = solved['metadata']
                    fields[method] = np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in solved['co_solved_samples'][pol]] for pol in ('VV', 'HH')])
                    one.update({'n': meta['dense_largest_system'], method + ' gate': meta['quality_gate']['passed'], method + ' condition': meta.get('condition_est_max')})
                    if method == 'fmm':
                        one.update(handed=[(e['reason'][:110], e['unknowns'], str(e['refused'])[:80]) for e in events.handed_over], solves=len(events))
                except Exception as error:
                    one[method + ' failed'] = f'{type(error).__name__}: {error}'[:160]
            if method == 'fmm':
                one['told'] = sorted({str(w.message)[:140] for w in told if 'GHOST switched' in str(w.message)})
            one[method + ' s'] = round(time.process_time() - started, 2)
        if len(fields) == 2:
            one['off'] = float(max(np.abs(fields['fmm'] - fields['dense']).max(1) / np.abs(fields['dense']).max(1)))
        print('ONE ' + json.dumps(one), flush=True)


def main():
    root, rest = os.path.abspath(sys.argv[1]), sys.argv[2:]
    seed, each = [int(v) for v in rest[:2]] + [1, 4][len(rest[:2]):]
    kinds = rest[2].split(',') if len(rest) > 2 else []
    names = [name for name in bodies(seed, each) if not kinds or name.split(' ')[0].rstrip(':') in kinds]
    jobs = [(name, 1 + (i % 6 == 5) * 2) for i, name in enumerate(names)]
    running, found = [], []
    for i in range(4):
        w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker', str(seed), str(each)], text=True,
                             env=dict(os.environ, STUDY=root), stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        w.stdin.write(json.dumps(jobs[i::4])), w.stdin.close()
        running.append(w)
    for w in running:
        found += [json.loads(line[4:]) for line in w.stdout if line.startswith('ONE ')]
        w.wait()
    done = [one for one in found if 'off' in one]
    print(f'{len(jobs)} bodies, {len(found)} came back, {len(done)} solved by both; unknowns {min(o["n"] for o in done)} to {max(o["n"] for o in done)}')
    worst = sorted(done, key=lambda one: -one['off'])
    print('largest differences: ' + '; '.join(f'{o["off"]:.1e} {o["name"]} (order {o["order"]}, {o["n"]} unknowns, condition {o["dense condition"]:.0e})' for o in worst[:4]))
    print(f'median difference {np.median([o["off"] for o in done]):.1e}')
    print('handed over: ' + str(dict(collections.Counter(h[0][:70] for one in done for h in one['handed']))))
    for one in found:
        gates = one.get('dense gate'), one.get('fmm gate')
        if one.get('off', 0) > 1e-9 or 'dense failed' in one or 'fmm failed' in one or gates[0] != gates[1]:
            print('   LOOK', {k: v for k, v in one.items() if k not in ('dense s', 'fmm s', 'solves')})
    lost = [name for name, _ in jobs if name not in {one['name'] for one in found}]
    print('no answer at all: ' + ', '.join(lost) if lost else 'every body came back')
    bad = lost or [o for o in found if o.get('off', 0) > 1e-9 or ('fmm failed' in o) != ('dense failed' in o)]
    print('LOOK AGAIN' if bad else 'ALL RIGHT')
    sys.exit(bool(bad))


if __name__ == '__main__':
    worker(int(sys.argv[2]), int(sys.argv[3])) if sys.argv[1] == '--worker' else main()
