"""The FMM's own check of thin sheets (UPD-173).

    python limits.py CHECKOUT PART...

exact=GHZ[,DEGREE]   coefficients of the FMM and of GHOST's oracle, against values worked out here with 40 digits
nearest=GHZ[,DEGREE]   the same for neighbors, on the same element and on the next ones, by integrals over the distance
margins[=K/N]        every scene, order and polarization of the FMM's tests: how close intact operators come to the limits
moved                sheets and bodies far from the origin
damage=N             operators damaged at random, one stored block at a time: what the limits of now let through and those of before refused
                     (a single number that is changed is not for this check: every near coefficient is evaluated twice, and all are sealed)
solve=GHZ[,DEGREE[,dense]]   the sheet of 2 m, solved with the FMM (and with Dense), with time, memory and warnings
SEED (environment) chooses other draws, SCENES (names with commas) some scenes for margins. Works with GHOST before and after the update.
"""
import os
import sys
import time
from pathlib import Path

tree_folder = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree_folder / 'tools/GHOST')]
import numpy as np                                                                  # noqa: E402

from ghost_backend.fmm import integrity, media, tree                                # noqa: E402
from tests import test_twod_fmm as given                                            # noqa: E402

SEED = int(os.environ.get('SEED', '0'))


def most_memory():
    """In GB, the most that this process has used so far."""
    if os.name == 'nt':
        import psutil
        return psutil.Process().memory_info().peak_wset / 1024 ** 3
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 ** 2


rng = np.random.default_rng(SEED)
NEW = hasattr(integrity, 'CURVED')
wrong = 0


def say(right, text):
    global wrong
    wrong += not right
    print('right' if right else 'WRONG', text, flush=True)


def limits(f):
    """The limits for the sum of a row's errors and for their root-sum-square."""
    if NEW:
        return f.comparison['limits']
    return integrity.SUM_LIMIT * f.slack, integrity.SQUARE_LIMIT * f.slack


def shares(f):
    """The two errors of the last comparison, as shares of their limits."""
    total, square = limits(f)
    c = f.comparison
    return max(c['row_error'], c['row_error_scaled']) / total, max(c['row_noise'], c['row_noise_scaled']) / square


# ---- coefficients with 40 digits --------------------------------------------

def exact_(what='20'):
    import mpmath as mp
    mp.mp.dps = 40
    ghz, degree = float(what.split(',')[0]), int((what.split(',') + ['1'])[1])
    began = time.perf_counter()
    with given.scope(degree, leaf=tree.LEAF):
        system = given.System('tapered card', ghz, 'TE')
        try:
            f = system.operator()
        except Exception as problem:
            print('      refused:', str(problem)[:200])
            return
    mesh, n = system.oracle.mesh, system.n
    places = [[mp.mpf(float(v)) for v in node.xy] for node in mesh.nodes]
    of_node = {}
    for element in mesh.elements:
        for node in element.node_ids:
            of_node.setdefault(node, []).append(tuple(element.node_ids))
    order = 14 if degree == 1 else 16
    spots, weights = [], []
    for guess in np.polynomial.legendre.leggauss(order)[0]:
        x = mp.findroot(lambda t: mp.legendre(order, t), mp.mpf(float(guess)))
        slope = order * (x * mp.legendre(order, x) - mp.legendre(order - 1, x)) / (x * x - 1)
        spots.append((x + 1) / 2); weights.append(1 / ((1 - x * x) * slope ** 2))
    k = 2 * mp.pi * mp.mpf(ghz) * 10 ** 9 / mp.mpf(299792458)

    def shape(ids, node):
        """(places, values, slopes along the element) of the function of one node on one element, times the weights."""
        a, b = places[ids[0]], places[ids[1]]
        length = mp.hypot(b[0] - a[0], b[1] - a[1])
        along = [mp.nint(degree * mp.hypot(places[i][0] - a[0], places[i][1] - a[1]) / length) / degree for i in ids]
        own = along[ids.index(node)]
        others = [t for i, t in zip(ids, along) if i != node]
        rows = []
        for t, w in zip(spots, weights):
            value = mp.fprod((t - o) / (own - o) for o in others)
            slope = mp.fsum(mp.fprod([1 / (own - o)] + [(t - q) / (own - q) for q in others if q != o]) for o in others) / length
            rows.append(((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])), value, slope, w * length))
        return rows, ((b[0] - a[0]) / length, (b[1] - a[1]) / length)

    def coefficient(i, j):
        total = mp.mpc(0)
        for one in of_node[i]:
            for two in of_node[j]:
                (left, t), (right, u) = shape(one, i), shape(two, j)
                facing = t[0] * u[0] + t[1] * u[1]
                for spot, value, slope, w in left:
                    for other, there, tilt, v in right:
                        r = mp.hypot(spot[0] - other[0], spot[1] - other[1])
                        total += w * v * (k * k * facing * value * there - slope * tilt) * mp.hankel2(0, k * r)
        return -mp.mpc(0, 1) / 4 * total

    ordered = sorted(of_node, key=lambda i: float(places[i][0]))
    norm = f.scales().norm
    off_ghost, off_fmm, apart = [], [], []
    columns = [ordered[int(q)] for q in rng.integers(n // 10, 9 * n // 10, 4)]
    for j in columns:
        unit = np.zeros(n, complex); unit[j] = 1.
        found = f @ unit
        at = ordered.index(j)
        steps = np.unique(np.concatenate((np.geomspace(3 * degree + 1, n - 30, 9).astype(int), rng.integers(n // 20, n - 30, 5))))
        for step in steps:
            for other in (at - step, at + step):
                if 5 <= other < n - 5 and len(off_ghost) < 1000:
                    i = ordered[other]
                    wanted = coefficient(i, j)
                    ghost = complex(media.exact(system.oracle, np.array([i]), np.array([j]))[0].ravel()[0])
                    off_ghost.append(float(abs(mp.mpc(ghost) - wanted)) / norm)
                    off_fmm.append(float(abs(mp.mpc(complex(found[i])) - wanted)) / norm)
                    apart.append(int(step))
    off_ghost, off_fmm, apart = map(np.array, (off_ghost, off_fmm, apart))
    far = apart > n // 20
    print(f'      {n} unknowns of order {degree} at {ghz:g} GHz, {len(apart)} coefficients in {time.perf_counter() - began:.0f} s; errors over the norm of the matrix:')
    for name, some in (('near and far', np.ones(len(apart), bool)), ('far', far)):
        print(f'      {name:12s} GHOST: largest {off_ghost[some].max():.1e}, mean {off_ghost[some].mean():.1e}; FMM: largest {off_fmm[some].max():.1e}, mean {off_fmm[some].mean():.1e}; '
              f'the mean of GHOST is {off_ghost[some].mean() / off_fmm[some].mean():.0f} times that of the FMM')
    print(f'      over a whole row: GHOST {off_ghost[far].mean() * n:.1e}, FMM {off_fmm[far].mean() * n:.1e}; the check saw {shares(f)[0] * limits(f)[0]:.1e}, allowed {limits(f)[0]:.0e}')
    say(off_ghost[far].mean() > 10 * off_fmm[far].mean() and off_fmm.max() < 1e-12, 'the FMM is the more exact side')


def nearest_(what='20'):
    import mpmath as mp
    mp.mp.dps = 34
    ghz, degree = float(what.split(',')[0]), int((what.split(',') + ['1'])[1])
    with given.scope(degree, leaf=tree.LEAF):
        system = given.System('tapered card', ghz, 'TE')
        f = built(system)
    mesh, n = system.oracle.mesh, system.n
    places = [[mp.mpf(float(v)) for v in node.xy] for node in mesh.nodes]
    of_node = {}
    for element in mesh.elements:
        for node in element.node_ids:
            of_node.setdefault(node, []).append(tuple(element.node_ids))
    k = 2 * mp.pi * mp.mpf(ghz) * 10 ** 9 / mp.mpf(299792458)
    gauss = [(mp.mpf(0), mp.mpf(1))]
    points = [mp.findroot(lambda t: mp.legendre(6, t), mp.mpf(float(g))) for g in np.polynomial.legendre.leggauss(6)[0]]
    gauss = [((x + 1) / 2, (1 - x * x) / (6 * mp.legendre(5, x)) ** 2) for x in points]
    ordered = sorted(of_node, key=lambda i: float(places[i][0]))
    norm, seen = f.scales().norm, []

    def on_line(ids, node, start, along):
        """Beginning, end, function and slope of one node's function on one element of a straight line."""
        spots = [(places[i][0] - start[0]) * along[0] + (places[i][1] - start[1]) * along[1] for i in ids]
        own, others = spots[ids.index(node)], [s for i, s in zip(ids, spots) if i != node]
        value = lambda s: mp.fprod((s - o) / (own - o) for o in others)
        slope = lambda s: mp.fsum(mp.fprod([1 / (own - o)] + [(s - q) / (own - q) for q in others if q is not o]) for o in others)
        return min(spots), max(spots), value, slope

    def coefficient(i, j):
        ids = of_node[i][0]
        a, b = places[ids[0]], places[ids[1]]
        length = mp.hypot(b[0] - a[0], b[1] - a[1]); along = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        total = mp.mpc(0)
        for one in of_node[i]:
            for two in of_node[j]:
                lo, hi, p, dp = on_line(one, i, a, along)
                low, high, q, dq = on_line(two, j, a, along)

                def overlap(u):
                    begin, end = max(lo, low - u), min(hi, high - u)
                    if end <= begin:
                        return mp.mpf(0)
                    return (end - begin) * mp.fsum(w * (k * k * p(s) * q(s + u) - dp(s) * dq(s + u)) for s, w in ((begin + x * (end - begin), w) for x, w in gauss))
                cuts = sorted({low - hi, low - lo, high - hi, high - lo} | ({mp.mpf(0)} if low < hi and lo < high else set()))
                cuts = [cuts[0]] + [c for before, c in zip(cuts, cuts[1:]) if c - before > length * mp.mpf(10) ** -9]
                total += mp.quad(lambda u: overlap(u) * mp.hankel2(0, k * abs(u)) if u else mp.mpf(0), cuts)
        return -mp.mpc(0, 1) / 4 * total
    begun = time.perf_counter()
    while time.perf_counter() - begun < 50:
        at = int(rng.integers(n // 10, 9 * n // 10))
        if not all(abs(float(((places[ordered[at + s + 1]][0] - places[ordered[at + s]][0]) * (places[ordered[at]][1] - places[ordered[at - 1]][1])
                              - (places[ordered[at + s + 1]][1] - places[ordered[at + s]][1]) * (places[ordered[at]][0] - places[ordered[at - 1]][0])))) < 1e-17 for s in range(-2 * degree, 4 * degree)):
            continue                                                                # a corner of the sheet is near
        j = ordered[at]
        unit = np.zeros(n, complex); unit[j] = 1.
        found = f @ unit
        for step in range(0, 2 * degree + 1):
            i = ordered[at + step]
            weight = system.oracle.weighted[i, j]
            wanted = coefficient(i, j) - mp.mpc(complex(weight))
            ghost = complex(media.exact(system.oracle, np.array([i]), np.array([j]))[0].ravel()[0])
            seen.append((step, len(of_node[i]), len(of_node[j]), float(abs(mp.mpc(ghost) - wanted)) / norm, float(abs(mp.mpc(complex(found[i])) - wanted)) / norm))
    seen = np.array(seen)
    print(f'      {n} unknowns of order {degree} at {ghz:g} GHz, {len(seen)} coefficients between neighbors; errors over the norm of the matrix:')
    for step in range(0, 2 * degree + 1):
        some = seen[seen[:, 0] == step]
        if len(some):
            print(f'      {step} nodes apart: GHOST at most {some[:, 3].max():.1e}, FMM at most {some[:, 4].max():.1e}')
    integrity.compare([f], system.oracle, 1, enforce=False)
    print(f'      the check saw {shares(f)[1] * limits(f)[1]:.1e} as root-sum-square, allowed {limits(f)[1]:.0e}')
    say(seen[:, 4].max() < 1e-12, 'the FMM is right to 12 digits between neighbors, too')


# ---- intact operators -------------------------------------------------------

def compared(f, oracle, count):
    """The largest shares of the limits in ``count`` comparisons, and how many would refuse the operator."""
    worst, refused = np.zeros(2), 0
    for _ in range(count):
        integrity.compare([f], oracle, int(rng.integers(2 ** 31)), enforce=False)
        worst = np.maximum(worst, shares(f)); refused += not integrity.acceptable(f.comparison)
    return worst, refused


def built(system):
    """An operator that is not refused while it is built."""
    kept = integrity.compare
    from ghost_backend.fmm import assembly
    try:
        integrity.compare = assembly.compare = lambda *a, **k: kept(*a, **dict(k, enforce=False))
        return system.operator()
    finally:
        integrity.compare = assembly.compare = kept


def margins_(part='1/1'):
    which, of = map(int, part.split('/'))
    scenes = [name for name in given.SCENES if not os.environ.get('SCENES') or name in os.environ['SCENES'].split(',')]
    every = [(name, degree, polarization, density) for name in scenes for degree in (1, 2, 3) for polarization in ('TE', 'TM')
             for density in ((20, 8) if degree == 1 else (4, 7) if degree == 2 else (4, 6))]
    refused_all = tried = 0
    for name, degree, polarization, density in every[which - 1::of]:
        with given.scope(degree):
            try:
                system = given.System(name, 1.1 if degree == 1 else 1.7, polarization, density=density)
                f = built(system)
            except (AssertionError, Exception) as problem:
                print(f'      {name}, order {degree}, {polarization}, {density} per wavelength: no FMM here: {str(problem)[:110]}')
                continue
            begun = time.perf_counter()
            worst, refused = compared(f, system.oracle, 4)
        tried += 4; refused_all += refused
        print(f'      {name}, order {degree}, {polarization}, {density} per wavelength, {f.n} unknowns: {100 * worst[0]:.0f} and {100 * worst[1]:.0f} % of the limits, {refused} of 4 refused, {time.perf_counter() - begun:.1f} s', flush=True)
    say(not refused_all, f'{refused_all} of {tried} comparisons of intact operators refuse them')


def moved_():
    kinds = dict(sheet=[(('1 -20 10 0 0', given.BENT, False),), given.TAPER, ''], body=[((given.METAL, given.kite(.5), True),), '', ''],
                 coated=[(('3 -20 0 1 0', 1.1 * given.BLOCK, True), ('4 -20 0 1 0', given.BLOCK, True)), '', '1 4.0 -0.4 1.5 -0.3\n'])
    for kind, (parts, impedances, dielectrics) in kinds.items():
        for degree in (1, 2):
            told = []
            for shift in (0., 3., 10., 30., 100.):
                given.SCENES['moved'] = [(properties, np.asarray(points) + [shift, -.3 * shift], closed) for properties, points, closed in parts], impedances, dielectrics
                with given.scope(degree):
                    system = given.System('moved', 12. if kind == 'sheet' else 5., 'TE')
                    f = built(system)
                    worst, refused = compared(f, system.oracle, 6)
                told.append(f'{shift:g} m: {100 * worst.max():.0f} % of a limit, {refused} of 6 refused')
            print(f'      {kind}, order {degree}, {f.n} unknowns, moved by ' + '; '.join(told), flush=True)


# ---- damaged operators ------------------------------------------------------

def damage_(count='200'):
    cases = [('tapered card', 1, 'TE', 2.), ('tapered card', 3, 'TE', 2.), ('tapered card', 2, 'TE', 2.), ('kite', 1, 'TM', .8), ('coated', 1, 'TE', .7), ('coated', 2, 'TM', 1.2), ('card and metal', 1, 'TE', 1.)]
    for name, degree, polarization, ghz in cases:
        with given.scope(degree):
            system = given.System(name, ghz, polarization)
            f = built(system)
            exact = given.Exact(system)
            truth = given.SelfCheck.true_error
            intact_error = truth(f, exact)
            missed, found, largest, smallest_found, between, single = 0, 0, 0., 1., [], []
            stored = {kind: given.coefficients(f, kind) for kind in ('near', 'source map', 'test map', 'translation')}
            for _ in range(int(count) // len(cases) + 1):
                kind = str(rng.choice([k for k in stored if stored[k]]))
                block = stored[kind][int(rng.integers(len(stored[kind])))]
                intact, size = block.copy(), 10 ** rng.uniform(-12, -2)
                how = str(rng.choice(['all', 'one', 'random']))
                if how == 'all':
                    block *= 1 + size
                elif how == 'one':
                    flat = tuple(int(rng.integers(s)) for s in block.shape)
                    block[flat] += size * abs(block).max()
                else:
                    block *= 1 + size * rng.standard_normal(block.shape)
                f.programs.clear(); f.spectra.clear()
                integrity.compare([f], exact, int(rng.integers(2 ** 31)), enforce=False)
                error = truth(f, exact)
                accepted, c = integrity.acceptable(f.comparison), f.comparison
                before = (max(c['row_error'], c['row_error_scaled']) <= 1e-11 * f.slack and max(c['row_noise'], c['row_noise_scaled']) <= 2e-12 * f.slack)
                if accepted and not before:
                    between.append(error)
                if how == 'one':
                    single += [error] * accepted
                elif accepted:
                    missed += 1; largest = max(largest, error)
                else:
                    found += 1; smallest_found = min(smallest_found, error)
                block[...] = intact
            f.programs.clear(); f.spectra.clear()
            total = limits(f)[0]
        say(max([largest, *between]) < 1e-8, f'{name}, order {degree}, {polarization}, {f.n} unknowns: {found} damaged blocks found (the smallest {smallest_found:.1e} of the norm over a row), '
            f'{missed} not (the largest {largest:.1e}); {len(between)} pass that the limits of before refused, the largest {max(between, default=0.):.1e}; intact {intact_error:.1e}, allowed {total:.0e}; '
            f'single numbers that no drawn row or column holds: {len(single)}')


# ---- whole solves -----------------------------------------------------------

def solve_(what='50,3'):
    parts = what.split(',')
    ghz, degree, dense = float(parts[0]), int((parts + ['1'])[1]), 'dense' in parts
    began = time.perf_counter()
    metadata, fields, warned = given.sweep('tapered card', ghz, 'compressed', degree, density=20 if degree == 1 else 6, count=24, leaf=tree.LEAF)
    seconds = time.perf_counter() - began
    print(f'      {ghz:g} GHz, order {degree}: {seconds:.1f} s, up to {most_memory():.1f} GB, warnings: {[text[:160] for text in warned]}', flush=True)
    say(not warned, 'the FMM did the whole solve')
    if dense:
        began = time.perf_counter()
        _, wanted, _ = given.sweep('tapered card', ghz, 'dense', degree, density=20 if degree == 1 else 6, count=24, leaf=tree.LEAF)
        off = abs(fields - wanted).max(0) / abs(wanted).max(0)
        say(off.max() < 1e-9, f'the fields differ from Dense by {off} of the peak (Dense took {time.perf_counter() - began:.1f} s)')


for part in sys.argv[2:]:
    name, _, value = part.partition('=')
    print(f'--- {part}', flush=True)
    begun = time.perf_counter()
    dict(exact=exact_, nearest=nearest_, margins=margins_, moved=moved_, damage=damage_, solve=solve_)[name](*([value] if value else []))
    print(f'--- {part}: {time.perf_counter() - begun:.0f} s', flush=True)
print(f'=== {" ".join(sys.argv[2:])}: {wrong} WRONG')
sys.exit(bool(wrong))
