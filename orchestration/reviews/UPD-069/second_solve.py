"""Radomes and layered bodies that GHOST solves a second time with the reversed potential: are the results right, and can a wrong one pass?

    second_solve.py CHECKOUT [PART,PART] [OLD_CHECKOUT]

round      layered cylinders, one to three layers, with metal, air or nothing inside, against Mie's series with 30 digits, which shares nothing with GHOST
shapes     ogives, boxes, L-shapes, stars and wedges with walls, foam, one or two metal parts inside, also two radomes of one material side by side,
           against cubic elements on a mesh drawn by hand, solved with the usual potential and without a limit
resonant   lossless rings of high permittivity right beside a narrow real resonance, against the same
mistakes   round and pointed radomes drawn with a mistake

Every body is solved as the app does (limit 1e6), and once more with the limit at half the condition number that it had, so that the second solve has to
take over also for small bodies. With OLD_CHECKOUT the results that it gives at once must come out the same. Errors are relative to the peak over the
angles. A certified result that is wrong by more than 2 percent would be the danger. Four processes; each part takes a minute or two.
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
sys.path[1:1] = [str(HERE.parent / part) for part in ('UPD-032', 'coated_bodies')]
import numpy as np
from contacts import by_hand, ring, text

C0, ANGLES = .299792458, [0., 13., 40., 77., 90., 145., 200., 285.]


# ---------------------------------------------------------------- the exact series

def exact(layers, core, f):
    """Mie's series for the way back, VV (field H along the axis) and HH. layers: [(outer radius, eps, mu)] from outside in; core: radius of the metal, or 0."""
    import mpmath as mp
    with mp.workdps(30):
        k0, known = 2 * mp.pi * mp.mpf(f) / mp.mpf(C0), {}
        found, out = [(mp.mpf(r), mp.mpc(e), mp.mpc(m)) for r, e, m in layers], []
        x = k0 * found[0][0]
        last = int(x + 12 * x ** (mp.mpf(1) / 3) + 12)

        def table(z):
            """J, J', Y, Y' of all orders: J each for itself, Y by its recurrence upward, which is stable."""
            if z not in known:
                j = [mp.besselj(n, z) for n in range(last + 2)]
                y = [mp.bessely(0, z), mp.bessely(1, z)]
                for n in range(1, last + 1):
                    y.append(2 * n / z * y[n] - y[n - 1])
                slope = lambda v: [-v[1]] + [(v[n - 1] - v[n + 1]) / 2 for n in range(1, last + 1)]
                known[z] = j, slope(j), y, slope(y)
            return known[z]
        for hard in (True, False):
            total = mp.mpc(0)
            for n in range(last + 1):
                state = None                                            # q u'/u at the inner side of the layer; None: metal or nothing
                for i in range(len(found) - 1, -1, -1):
                    r, e, m = found[i]
                    inner = found[i + 1][0] if i + 1 < len(found) else mp.mpf(core)
                    k, q = k0 * mp.sqrt(e) * mp.sqrt(m), 1 / (e if hard else m)
                    if state is None and not core:
                        a, b = mp.mpf(1), mp.mpf(0)
                    else:
                        j, dj, y, dy = (v[n] for v in table(k * inner))
                        if state is None:
                            a, b = (-dy, dj) if hard else (-y, j)
                        else:
                            a, b = state * y - q * k * dy, q * k * dj - state * j
                    j, dj, y, dy = (v[n] for v in table(k * r))
                    state = q * k * (a * dj + b * dy) / (a * j + b * y)
                j, dj, y, dy = (v[n] for v in table(x))
                total += (2 if n else 1) * (-1) ** n * -(k0 * dj - state * j) / (k0 * (dj - 1j * dy) - state * (j - 1j * y))
            out.append(complex(total))
    return np.array(out)


def poles(layers, core, n, hard, low, high):
    """Complex frequencies of mode n, by the secant method from many starts, in double precision."""
    from scipy.special import h2vp, hankel2, jv, jvp, yv, yvp

    def value(f):
        k0, state = 2 * np.pi * f / C0, None
        for i in range(len(layers) - 1, -1, -1):
            r, e, m = layers[i]
            inner, k, q = (layers[i + 1][0] if i + 1 < len(layers) else core), k0 * np.sqrt(complex(e) * m), 1 / (e if hard else m)
            if state is None and not core:
                a, b = 1., 0.
            elif state is None:
                a, b = (-yvp(n, k * inner), jvp(n, k * inner)) if hard else (-yv(n, k * inner), jv(n, k * inner))
            else:
                a, b = -(q * k * yvp(n, k * inner) - state * yv(n, k * inner)), q * k * jvp(n, k * inner) - state * jv(n, k * inner)
            state = q * k * (a * jvp(n, k * r) + b * yvp(n, k * r)) / (a * jv(n, k * r) + b * yv(n, k * r))
        x = k0 * layers[0][0]
        return h2vp(n, x) * k0 / hankel2(n, x) - state
    found = []
    with np.errstate(all='ignore'):
        for start in np.linspace(low, high, 60):
            a, b = complex(start), start * (1 + 2e-4 + 2e-5j)
            u, v = value(a), value(b)
            for _ in range(50):
                if not np.isfinite(v) or u == v or abs(b - a) < 1e-13 * abs(b):
                    break
                a, b, u = b, b - v * (b - a) / (v - u), v
                v = value(b)
            if np.isfinite(v) and abs(b - a) < 1e-10 * abs(b) and low < b.real < high and 0 < b.imag < .01 * b.real and not any(abs(b - c) < 1e-9 * abs(b) for c in found):
                found.append(b)
    return found


# ---------------------------------------------------------------- the bodies

def circle(radius, sides, turn=1):
    t = -turn * 2 * np.pi * np.arange(sides + 1) / sides
    radius = radius * np.sqrt(np.pi / (.5 * sides * np.sin(2 * np.pi / sides)))
    points = np.stack([radius * np.cos(t), radius * np.sin(t)], 1)
    points[-1] = points[0]
    return points.tolist()


def number(value):
    return f'{complex(value).real:.12g} {complex(value).imag:.12g}'


def cylinder(layers, core, sides):
    """The drawing: air (1, 1) between layers is no material of its own."""
    solid = [i for i, (_, e, m) in enumerate(layers) if (e, m) != (1, 1)]
    name, parts = {i: j + 1 for j, i in enumerate(solid)}, []
    for i, (r, _, _) in enumerate(layers):
        out, into = name.get(i - 1), name.get(i)
        if out and into:
            parts.append((f'5 -20 0 {out} {into}', circle(r, sides)))
        elif out or into:
            parts.append((f'3 -20 0 {into or out} 0', circle(r, sides, 1 if into else -1)))
    if core:
        into = name.get(len(layers) - 1)
        parts.append((f'4 -20 0 {into} 0' if into else '2 -20 0 0 0', circle(core, sides)))
    return parts, '\n'.join(f'{name[i]} {number(layers[i][1])} {number(layers[i][2])}' for i in solid)


def round_bodies(count, seed=11):
    rng, found = np.random.default_rng(seed), []
    while len(found) < count:
        f, wave = 10., C0 / 10
        r, layers = wave * rng.uniform(1., 4.), []
        loss = lambda: 0. if rng.random() < .3 else 10 ** rng.uniform(-4, -.3)
        for i in range(rng.integers(1, 4)):
            e = complex(rng.uniform(1.05, 9), 0) * (1 - 1j * loss())
            m = 1 if rng.random() < .7 else rng.uniform(1, 3) * (1 - 1j * loss())
            layers.append((r, e, m))
            r *= 1 - rng.choice([.01, .03, .1, .3])
        if rng.random() < .6:
            layers.append((r, 1, 1))
            r *= rng.uniform(.2, .8)
        core = r if rng.random() < .7 else 0.
        if not core and len(layers) < 2:
            continue
        fastest = max(abs(np.sqrt(complex(e) * m)) for _, e, m in layers)
        if 2 * np.pi * layers[0][0] / wave * fastest > 45:
            continue
        sides = int(np.ceil(2 * np.pi * layers[0][0] / wave * max(fastest, 1.5) * 3))
        found.append(dict(layers=layers, core=core, f=f, sides=sides))
    return found


def resonant_bodies(count, seed=12):
    rng, found = np.random.default_rng(seed), []
    while len(found) < count:
        radius, eps = .05, float(rng.choice([5., 8., 11.]))
        layers, core = [(radius, eps, 1)], 0.
        inner = radius * (1 - rng.choice([.15, .3, .5]))
        if rng.random() < .6:
            layers.append((inner, 1, 1)); core = inner * rng.uniform(.3, .8)
        else:
            core = inner
        n, hard = int(rng.integers(3, 13)), bool(rng.integers(2))
        wave = n * C0 / (2 * np.pi * radius)
        modes = [p for p in poles(layers, core, n, hard, 1.02 * wave / np.sqrt(eps), .9 * wave) if 1e-7 < p.imag / p.real < 3e-4]
        if not modes:
            continue
        mode = modes[rng.integers(len(modes))]
        f = mode.real + rng.choice([-1, 1]) * mode.imag * 10 ** rng.uniform(-1, 2.5)
        found.append(dict(layers=layers, core=core, f=float(f), sides=120, note=f'n={n}, width {2 * mode.imag / mode.real:.0e}, {abs(f - mode.real) / mode.imag:.1f} half widths beside it'))
    return found


def outline(kind, x, y):
    """A clockwise closed polygon around the origin, half as long as x and as high as y."""
    if kind == 'box':
        return ring(x, y)
    if kind == 'ogive':
        t = np.linspace(-1, 1, 9)
        return [(x * v, y * (1 - v * v)) for v in t] + [(x * v, -y * (1 - v * v)) for v in t[-2::-1]]
    if kind == 'L':
        return [(a * x + .6 * x, b * y + .45 * y) for a, b in ((-1, -1), (-1, 1), (-.2, 1), (-.2, .1), (1, .1), (1, -1), (-1, -1))]       # every point is seen from the origin
    if kind == 'star':
        t = np.pi - np.pi * np.arange(11) / 5
        return [(x * r * np.cos(a), y * r * np.sin(a)) for a, r in zip(t, [1, .65] * 5 + [1])]
    return [(-x, -y), (-x, y), (x, 0), (-x, -y)]                        # a wedge


def scaled(points, by, dx=0., dy=0., back=False):
    moved = [(x * by + dx, y * by + dy) for x, y in points]
    return moved[::-1] if back else moved


def shaped_bodies(count, seed=13):
    rng, found = np.random.default_rng(seed), []
    kinds = ['ogive', 'box', 'L', 'star', 'wedge']
    for i in range(count):
        f, wave, kind = 10., C0 / 10, kinds[i % 5]
        x, y = wave * rng.uniform(.8, 1.7), wave * rng.uniform(.5, .9)
        wall, eps, loss = float(rng.choice([.7, .85, .93])), rng.uniform(2, 6), 0. if rng.random() < .4 else 10 ** rng.uniform(-3, -.8)
        out = outline(kind, x, y)
        foam = rng.random() < .5
        material = [f'1 {number(eps * (1 - 1j * loss))} ' + (number(1) if rng.random() < .7 else number(rng.uniform(1, 3) * (1 - .1j)))]
        if foam:
            material.append(f'2 {number(rng.uniform(1.05, 1.6) * (1 - 1j * 10 ** rng.uniform(-4, -2)))} 1 0')
        metal = '4 -20 0 2 0' if foam else '2 -20 0 0 0'
        px, py = (0, 0) if kind == 'L' else (-.45 * x, 0) if kind == 'wedge' else (-.1 * x, 0)
        inside = [(metal, scaled(outline('box', .25 * x, .12 * y), 1, px, py))]
        if rng.random() < .4 and kind in ('box', 'ogive'):
            inside.append((metal, scaled(outline('wedge', .1 * x, .2 * y), 1, .45 * x, .05 * y)))
        one = [('3 -20 0 1 0', out), ('5 -20 0 1 2', scaled(out, wall)) if foam else ('3 -20 0 1 0', scaled(out, wall, back=True)), *inside]
        note = f'{kind}, wall {wall}, {"foam" if foam else "air"}, {len(inside)} metal'
        if rng.random() < .35:
            one = [(k, scaled(p, 1, 0, 1.15 * y)) for k, p in one] + [(k, scaled(p, 1, .3 * x, -1.15 * y)) for k, p in one]
            note += ', two side by side'
        found.append(dict(parts=one, material='\n'.join(material), f=f, note=note))
    return found


def mistaken():
    """name: (drawn, meant or None, materials). None: no other drawing is meant, the drawing itself is solved on a finer mesh."""
    w = C0 / 10
    glass, both = '1 3.2 -0.03 1 0', '1 3.2 -0.03 1 0\n2 1.1 -0.001 1 0'
    skin, hole, plate = circle(2 * w, 96), circle(1.8 * w, 96, -1), ring(.8 * w, .1 * w)
    og, small = outline('ogive', 2.5 * w, 1. * w), scaled(outline('ogive', 2.5 * w, 1. * w), .9, back=True)
    good = [('3 -20 0 1 0', skin), ('3 -20 0 1 0', hole), ('2 -20 0 0 0', plate)]
    pointed = [('3 -20 0 1 0', og), ('3 -20 0 1 0', small), ('2 -20 0 0 0', scaled(plate, .7))]
    move = lambda points, dx, dy=0.: scaled(points, 1, dx, dy)
    bent = [list(p) for p in hole]
    bent[10] = [bent[10][0] * 1.105, bent[10][1] * 1.105]                 # one corner of the inner contour almost at the outer one
    cross = [list(p) for p in hole]
    cross[10] = [cross[10][0] * 1.2, cross[10][1] * 1.2]                  # and one beyond it
    loop = [list(p) for p in hole]
    loop[10], loop[12] = loop[12], loop[10]                              # the contour crosses itself
    return {
        'round, nothing wrong': (good, good, glass),
        'pointed, nothing wrong': (pointed, pointed, glass),
        'both contours the wrong way around': ([(good[0][0], skin[::-1]), (good[1][0], hole[::-1]), good[2]], good, glass),
        'only the pointed skin the wrong way around': ([(pointed[0][0], og[::-1]), *pointed[1:]], pointed, glass),
        'only the pointed hole the wrong way around': ([pointed[0], (pointed[1][0], small[::-1]), pointed[2]], pointed, glass),
        'metal half in the wall': ([*good[:2], ('2 -20 0 0 0', move(plate, 1.1 * w))], good, glass),
        'metal outside, touching the skin': ([*good, ('2 -20 0 0 0', move(ring(.3 * w, .1 * w), 2.3 * w))], [*good, ('2 -20 0 0 0', move(ring(.3 * w, .1 * w), 2.3 * w + 1e-4))], glass),
        'metal 0.1 micrometers outside the skin': ([*good, ('2 -20 0 0 0', move(ring(.3 * w, .1 * w), 2.3 * w + 1e-7 + 2e-5))], [*good, ('2 -20 0 0 0', move(ring(.3 * w, .1 * w), 2.3 * w + 1e-4))], glass),
        'a corner of the hole almost through the wall': ([good[0], ('3 -20 0 1 0', bent), good[2]], None, glass),
        'a corner of the hole through the wall': ([good[0], ('3 -20 0 1 0', cross), good[2]], good, glass),
        'the hole crosses itself': ([good[0], ('3 -20 0 1 0', loop), good[2]], good, glass),
        'the hole drawn twice': ([*good, good[1]], good, glass),
        'a second hole 1 micrometer inside the first': ([*good[:2], ('3 -20 0 1 0', circle(1.8 * w - 1e-6, 96)), ('3 -20 0 1 0', circle(1.5 * w, 96, -1)), good[2]],
                                                         [good[0], ('3 -20 0 1 0', circle(1.5 * w, 96, -1)), good[2]], glass),
        'the hole forgotten': ([good[0], good[2]], good, glass),
        'the hole forgotten, metal declared as coated': ([good[0], ('4 -20 0 1 0', plate)], good, glass),
        'foam, its metal declared in the wall material': ([good[0], ('5 -20 0 1 2', hole[::-1]), ('4 -20 0 1 0', plate)], [good[0], ('5 -20 0 1 2', hole[::-1]), ('4 -20 0 2 0', plate)], both),
        'foam contour the wrong way around': ([good[0], ('5 -20 0 1 2', hole), ('4 -20 0 2 0', plate)], [good[0], ('5 -20 0 1 2', hole[::-1]), ('4 -20 0 2 0', plate)], both),
        'two radomes that overlap': ([*good, *[(k, move(p, 3.9 * w)) for k, p in good]], [*good, *[(k, move(p, 4.01 * w)) for k, p in good]], glass),
        'two radomes 1 micrometer apart': ([*good, *[(k, move(p, 4 * w * np.sqrt(np.pi / (48 * np.sin(np.pi / 48))) + 1e-6)) for k, p in good]], None, glass),
    }


# ---------------------------------------------------------------- the runs

def app(parts, material, f, limit, **more):
    """As the app does: Automatic mesh, two meshes compared."""
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.runs.setup import DEFAULT_QUALITY
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    options = dict(factorization='dense', assembly_threads=1, blas_threads=1, rhs_compression='off', mesh_strategy='adaptive', **more)
    begun = time.time()
    try:
        with execution_scope(options, limit_blas=True):
            result = solve_monostatic_rcs_2d_certified(build_geometry_snapshot(*parse_geometry(text(parts, material))), [f], ANGLES, geometry_units='meters', material_base_dir='.',
                                                       quality_thresholds=dict(DEFAULT_QUALITY, condition_est_max=limit))
    except Exception as refused:
        return None, dict(refused=type(refused).__name__ + ': ' + ' '.join(str(refused).split())[:400], s=time.time() - begun)
    meta = result['metadata']
    field = np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['co_solved_samples'][pol]] for pol in ('VV', 'HH')])
    return field, dict(condition=meta['condition_est_max'], second=next((k for k in ('core_coating_retry', 'reversed_potential_retry') if k in meta), ''),
                       certified=bool(meta['mesh_convergence_certified']), n=meta['dense_largest_system'], s=time.time() - begun)


def fine(parts, material, f, straight):
    from coated_boxes import run
    drawn = by_hand(parts, material, f, 12, .2, 1.) if straight else by_hand(parts, material, f, 6, .15, 1e-6)
    os.environ['GHOST_2D_COATING_POTENTIAL'] = ''
    return run(drawn, material, f, 3, ANGLES, mesh_grading=False, enforce_mesh_density=False)


def worker(part, old):
    for one in json.loads(sys.stdin.read()):
        begun, straight = time.time(), part in ('round', 'resonant')
        if straight:
            layers = [(r, complex(*e), complex(*m)) for r, e, m in one['layers']]
            layers = [(r, 1, 1) if (e, m) == (1, 1) else (r, e, m) for r, e, m in layers]
            parts, material = cylinder(layers, one['core'], one['sides'])
        else:
            parts, material = one['parts'], one['material']
        field, first = app(parts, material, one['f'], 1e6)
        said = dict(id=one['id'], app=first, field=None if field is None else [field.real.tolist(), field.imag.tolist()])
        if not old:
            try:
                if part == 'round':
                    true = 4 * exact(layers, one['core'], one['f'])[:, None] * np.ones(len(ANGLES))
                else:
                    meant = one.get('meant') or parts
                    true, _ = fine(meant, one.get('meant_material') or material, one['f'], straight or len(meant[0][1]) > 40)   # corners of a circle need no finer mesh
                    if part == 'resonant':
                        os.environ['GHOST_2D_COATING_POTENTIAL'] = 'reversed'
                        from coated_boxes import run
                        other = run(by_hand(parts, material, one['f'], 12, .2, 1.), material, one['f'], 3, ANGLES, mesh_grading=False, enforce_mesh_density=False)[0]
                        said['truths'] = float((np.abs(true - other).max(1) / np.abs(true).max(1)).max())
                        os.environ['GHOST_2D_COATING_POTENTIAL'] = ''
            except Exception as failed:
                true = None
                said['no_truth'] = ' '.join(str(failed).split())[:200]

            def error(some):
                if some is None or true is None:
                    return None
                turned = np.exp(1j * np.angle(np.sum(some * true.conj()))) if part == 'round' else 1.      # GHOST's phase of the whole field
                return float((np.abs(some - turned * true).max(1) / np.abs(true).max(1)).max())
            first['error'] = error(field)
            # the second solve is made to take over, whatever the size of the body
            os.environ['GHOST_2D_COATING_POTENTIAL'] = 'standard' if first.get('second') else ''
            usual = app(parts, material, one['f'], 1e14) if first.get('second') or field is None else (field, first)
            os.environ['GHOST_2D_COATING_POTENTIAL'] = ''
            said['usual'] = dict(usual[1], error=error(usual[0]))
            if usual[0] is not None:
                forced, second = app(parts, material, one['f'], usual[1]['condition'] / 2)
                said['forced'] = dict(second, error=error(forced))
        said['total'] = time.time() - begun
        print('ONE ' + json.dumps(said), flush=True)


def campaign(tree, old, part, jobs):
    plain = lambda v: [complex(v).real, complex(v).imag]
    for i, one in enumerate(jobs):
        one['id'] = i
        if 'layers' in one:
            one['layers'] = [[r, plain(e), plain(m)] for r, e, m in one['layers']]
    running, found = [], {'': {}, 'old': {}}
    for root, which, count in ((tree, '', 3 if old or part == 'mistakes' else 4), *(((old, 'old', 1),) if old else ())):
        env = dict(os.environ, PYTHONPATH=os.pathsep.join((root, os.path.join(root, 'tools', 'GHOST'))), GHOST_2D_COATING_POTENTIAL='')
        for some in range(count):
            w = subprocess.Popen([sys.executable, '-W', 'ignore', os.path.abspath(__file__), '--worker', part, which], env=env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            w.stdin.write(json.dumps(jobs[some::count])), w.stdin.close()
            running.append((w, which))
    for w, which in running:
        for line in w.stdout:
            if line.startswith('ONE '):
                said = json.loads(line[4:]); found[which][said['id']] = said
                print(jobs[said['id']].get('note', said['id']), shown(said['app']), f"[{said['total']:.0f} s]", file=sys.stderr, flush=True)
    return found[''], found['old']


def shown(run):
    if run is None:
        return 'nothing'
    if 'refused' in run:
        return 'refused (' + ('condition number' if 'condition_est' in run['refused'] else run['refused'][:110]) + ')'
    return f"{'second solve' if run['second'] else 'at once'}, condition {run['condition']:.1e}, error " + ('?' if run.get('error') is None else f"{run['error']:.1e}")


def main():
    tree = os.path.abspath(sys.argv[1])
    old = next((os.path.abspath(a) for a in sys.argv[2:] if os.path.isdir(a)), None)
    parts = next((a.split(',') for a in sys.argv[2:] if not os.path.isdir(a)), ['round', 'shapes', 'resonant', 'mistakes'])
    bad = 0
    for part in parts:
        begun = time.time()
        if part == 'mistakes':
            cases = mistaken()
            jobs = [dict(parts=drawn, meant=meant, material=material, f=10., note=name) for name, (drawn, meant, material) in cases.items()]
        else:
            jobs = dict(round=round_bodies, shapes=shaped_bodies, resonant=resonant_bodies)[part](dict(round=36, shapes=25, resonant=24)[part])
        new, before = campaign(tree, old, part, jobs)
        lines, danger, other, taken = [], [], [], []
        for one in jobs:
            said = new.get(one['id'])
            name = one.get('note') or (f"{len(one['layers'])} layers, radius {one['layers'][0][0] / C0 * 10:.1f} waves, " + ('metal inside' if one['core'] else 'no metal'))
            if said is None:
                lines.append(f'   {name}: STOPPED'); bad += 1; continue
            lines.append(f"   {name}: app {shown(said['app'])}; usual {shown(said.get('usual'))}; made to solve again: {shown(said.get('forced'))}"
                         + (f"; the two truths {said['truths']:.0e} apart" if 'truths' in said else '') + (f"; no truth: {said['no_truth']}" if 'no_truth' in said else '') + f" [{said['total']:.0f} s]")
            for what in ('app', 'forced'):
                run = said.get(what) or {}
                if run.get('second') and run.get('error') is not None:
                    taken.append(run['error'])
                if run.get('error') is not None and run['error'] > .02 and run['condition'] < 1e6:
                    stopped = 'refused' in said['usual'] or said['usual'].get('condition', 0) > 1e6
                    danger.append(f"{name}: {what} {shown(run)}{', the limit stopped the usual one' if stopped else ', and so is the usual one: ' + shown(said['usual'])}")
            if old and one['id'] in before:
                a, b = before[one['id']], said
                if a['field'] is not None and (b['field'] is None or a['field'] != b['field']):
                    off = None if b['field'] is None else float(np.abs(np.subtract(a['field'], b['field'])).max() / np.abs(np.array(a['field'])).max())
                    other.append(f"{name}: before {shown(a['app'])}, now {shown(b['app'])}" + ('' if off is None else f', {off:.0e} of the peak apart'))
        errors = sorted(taken)
        print(f'== {part}: {len(jobs)} bodies in {time.time() - begun:.0f} s')
        print('\n'.join(lines))
        refused_before = sum(before[i]['field'] is None for i in before)
        print(f"   {sum(bool((new[i]['app']).get('second')) for i in new)} got their result from a second solve in the app, {sum(new[i]['field'] is None for i in new)} are refused" + (f' ({refused_before} before)' if old else ''))
        if errors:
            print(f'   errors of the {len(errors)} second solves: median {errors[len(errors) // 2]:.1e}, largest {errors[-1]:.1e}')
        print(f'   {len(danger)} results wrong by more than 2 percent below the limit' + ''.join('\n      ' + d for d in danger))
        if old:
            print(f'   {len(other)} results other than before' + ''.join('\n      ' + d for d in other))
        bad += len(danger) if part != 'mistakes' else sum('the limit stopped' in d for d in danger)
    print('ALL RIGHT' if not bad else f'{bad} TO LOOK AT')


if __name__ == '__main__':
    worker(sys.argv[2], sys.argv[3]) if sys.argv[1] == '--worker' else main()
