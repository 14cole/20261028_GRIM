"""fastener_exact.py CHECKOUT half|coated|weak|guided|air [GHZ=10] [check] [accept] [only=NUMBER,...] [step=5] [N=0]

"Fastener in a flat skin" against answers that don't come from GHOST.

half    metal half spheres on metal, by images and the series of a sphere
coated  half spheres with one or two coatings on bare metal, the same way with layers
weak    a round plug in a coated skin whose material differs from the coating by a few percent. To first order its
        response is k^2/(4 pi) times the integral of (d eps E.E - d mu H.H) over the plug, with the field that the skin
        has without it. What is left out is of the order of the difference itself: 5 percent, 0.4 dB.
guided  the same plug in a coating that is thick enough to guide a wave along the skin, with the index named. The plates' radii
        differ by a third of a wavelength, so a wave of index 1.5 comes back from every edge with the same phase. ``accept`` is
        always on here: the first line says whether GHOST would have refused the case.
air     a metal half sphere on metal under a flat layer of air, eps = mu = 1 (DOME=.025 DEEP=.03 wavelengths). The layer changes nothing.
        EPS=1.05 makes it a light foam; the bare half sphere is then the answer to within a few tenths of a dB.

``check`` solves with the finer comparison mesh as well, as the page does. ``accept`` lifts GHOST's own limit for what the plates
may leave over, to see how good the refused ones are. ``both`` works out every case a second time from the same solves, with the
skin's impedance for a wave that runs along it instead of the one at the look's angle (a trial of mine). Levels in dBsm, VV and HH.
"""
import os, sys, time
tree, kind = sys.argv[1:3]
sys.path[:0] = [tree, tree + '/tools/GHOST', os.path.dirname(os.path.abspath(__file__)),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../cross_review/results/second_round/scripts')]
import numpy as np
from scipy.special import j1
import exact
from ghost_kit import snapshot
from ghost_backend.bor import fastener
from ghost_backend.bor.fastener import solve_fastener_rcs_bor
opt = dict(a.split('=') for a in sys.argv[3:] if '=' in a)
GHZ, CHECK, STEP = float(opt.get('GHZ', 10)), 'check' in sys.argv, float(opt.get('step', 5))
WAVE = exact.C0 / GHZ / 1e9
LOOKS = np.arange(0., 90. + 1e-9, STEP)
LIMIT = fastener.MISFIT, fastener.MISFIT_PER_WAVELENGTH
if 'accept' in sys.argv or kind == 'guided': fastener.MISFIT = 1e9


# --- the trial: the wave from a plate's edge runs along the skin, so the impedance for 90 degrees counts at every look
SEEN = {}


def along_the_skin(skin, materials, ghz, scale, looks):
    if not skin.media: return fastener.skin_admittances.__wrapped__(skin, materials, ghz, scale, np.full(len(looks), 90.))
    k0, heights, out = 2 * np.pi * ghz * 1e9 / exact.C0, [h for _, h, _ in skin.lines], []
    for channel in ('VV', 'HH'):
        s = 0j
        for medium, upper, lower in list(zip(skin.media, heights[:-1], heights[1:]))[::-1]:
            eps, mu = materials.get_medium(medium, ghz); square = complex(eps * mu) - 1.; q = np.sqrt(square); high = k0 * (upper - lower) * scale
            t = 1j * np.tan(high * q) / q if q else 1j * high          # no division by zero in a layer of air
            s = (s + square / eps * t) / (1 + eps * s * t) if channel == 'VV' else (s + mu * t) / (1 + s * square * t / mu)
        out.append(np.full(len(looks), s if channel == 'VV' else (1 / s if s else np.inf)))
    return out


def listen():
    told, sums = fastener.skin_admittances, fastener.endless_skin
    def admittances(skin, materials, ghz, scale, looks):
        SEEN.update(rows=[], other=along_the_skin(skin, materials, ghz, scale, looks), size=skin.size * scale / WAVE, looks=np.asarray(looks))
        return told(skin, materials, ghz, scale, looks)
    def endless(*a):
        SEEN['rows'].append(a); return sums(*a)
    admittances.__wrapped__, SEEN['sums'] = told, sums
    fastener.skin_admittances, fastener.endless_skin = admittances, endless


if 'both' in sys.argv: listen()


def again():
    """The same plates with the other impedance: amplitudes and what is left over, as GHOST counts it."""
    n, parts = len(LOOKS), [SEEN['sums'](*row[:4], other) for row, other in zip(SEEN['rows'][:2], SEEN['other'])]
    values, rest = np.array([v for v, _ in parts]), np.array([m for _, m in parts])
    straight = SEEN['looks'] == 0.; values[:, straight] = values[:, straight].mean(axis=0)
    return values[:, :n], dict(zip(('VV', 'HH'), np.linalg.norm(rest[:, n:], axis=1) / np.linalg.norm(values[:, n:], axis=1)))


def arc(r, pieces=36):
    t = np.radians(np.linspace(0., 90., pieces + 1))
    points = np.c_[r * np.sin(t), r * np.cos(t)] * np.sqrt(t[1] / np.sin(t[1]))
    points[np.abs(points) < 1e-15] = 0.
    return points


def solved(parts, media):
    if 'N' in opt: parts = [(' '.join([line.split()[0], opt['N'], *line.split()[2:]]), *rest) for line, *rest in parts]     # N=-20: panels per wavelength
    lines = '\n'.join('%d %.12g %.12g %.12g %.12g' % (i + 1, e.real, e.imag, m.real, m.imag) for i, (e, m) in enumerate(media))
    start = time.time()
    out = solve_fastener_rcs_bor(snapshot(parts, dielectrics=lines), [GHZ], LOOKS.tolist(), geometry_units='meters', mesh_certification=CHECK)
    f = np.array([[complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in out['co_solved_samples'][c]] for c in ('VV', 'HH')])
    return f, out['metadata']['fastener_in_flat_skin'][0]['misfit'], time.time() - start


def tell(name, f, right, misfit, seconds):
    table(name, f, right, misfit, seconds)
    if 'both' in sys.argv:
        f, misfit = again(); limit = LIMIT[0] + LIMIT[1] * SEEN['size']
        table(f'   THE SAME with the impedance along the skin (GHOST would {"take" if max(misfit.values()) <= limit else "REFUSE"} it, limit {limit:.2f})', f, right, misfit, 0.)


def table(name, f, right, misfit, seconds):
    a, b = exact.db(f), exact.db(right)
    shown = b > b.max() - 40.
    off = np.where(shown, a - b, 0.)
    phase = np.degrees(np.angle(f / right))
    turn = np.degrees(np.angle(np.sum(f[:, 1:-1] * right[:, 1:-1].conj())))
    print(f'{os.path.basename(tree)}, {GHZ:g} GHz: {name}; left over {misfit["VV"]:.2f}/{misfit["HH"]:.2f}; {seconds:.0f} s')
    for c in (0, 1):
        s = LOOKS < 89.9 if c else np.ones(len(LOOKS), bool)
        s &= shown[c]
        print('   %s largest error %.1f dB (0 to 80 degrees %.1f dB), phase %s off by at most %.0f degrees around %.0f' % (
            ('VV', 'HH')[c], np.abs(off[c][s]).max(), np.abs(off[c][s & (LOOKS < 80.1)]).max(), ('VV', 'HH')[c],
            np.abs((phase[c][s & (LOOKS < 80.1)] - turn + 180) % 360 - 180).max(), turn))
    for title, row in (('aspect', LOOKS), ('exact VV', b[0]), ('GHOST VV', a[0]), ('exact HH', b[1]), ('GHOST HH', a[1])):
        print('   %-9s' % title + ''.join('%7.1f' % v for v in row[::max(1, len(row) // 19)]), flush=True)


def slab(eps, mu, thick):
    """E and H (times eta0) inside a coating on metal, for a unit plane wave: functions of the height above the metal."""
    k0 = 2. * np.pi / WAVE
    s, c = np.sin(np.radians(LOOKS)), np.maximum(np.cos(np.radians(LOOKS)), 1e-9)
    kz = k0 * np.sqrt(complex(eps * mu) - s ** 2)
    tm = 1j * kz / (k0 * eps) * np.tan(kz * thick)
    te = 1j * k0 * mu / kz * np.tan(kz * thick)
    h, e = 2. * c / (c + tm) / np.cos(kz * thick), 2. * te * c / (te * c + 1.) / np.sin(kz * thick)
    vv = lambda z: ((-1j / (k0 * eps) * kz * h * np.sin(kz * z), s / eps * h * np.cos(kz * z)), (h * np.cos(kz * z),))
    hh = lambda z: ((e * np.sin(kz * z),), (-1j / (k0 * mu) * kz * e * np.cos(kz * z), -s / mu * e * np.sin(kz * z)))
    return vv, hh


wanted = [int(x) for x in opt['only'].split(',')] if 'only' in opt else None
if kind == 'half':
    for number, r in enumerate((.02, .1, .25, .5, 1.)):
        if wanted is None or number in wanted:
            a = r * WAVE
            f, misfit, seconds = solved([('2 0 0 0 0', np.vstack([arc(a), [[1.3 * a, 0.]]]), False)], [])
            tell(f'{number}: metal half sphere, radius {r} wavelengths', f, exact.half_sphere(a, [], GHZ, LOOKS), misfit, seconds)
if kind == 'coated':
    cases = [(.1, [(.13, 4 - .4j, 1.2 - .3j)]), (.25, [(.28, 3 - .01j, 1 + 0j)]), (.1, [(.12, 8 - 1j, 2 - 1j), (.15, 2.5 - .02j, 1 + 0j)]),
             (.02, [(.03, 10 - 2j, 1.5 - .5j)]), (.5, [(.55, 6 - 1j, 1 + 0j)])]
    for number, (r, layers) in enumerate(cases):
        if wanted is None or number in wanted:
            a, count = r * WAVE, len(layers)
            radii = [a] + [WAVE * out for out, *_ in layers]
            ends = [arc(r)[-1, 0] for r in radii]
            # Material 1 is the outermost.
            parts = [(f'4 0 0 {count} 0', np.vstack([arc(a), [[ends[1], 0.]]]), False)]
            for i in range(1, count):
                parts += [(f'5 0 0 {count - i} {count - i + 1}', arc(radii[i]), False), (f'4 0 0 {count - i} 0', [[ends[i], 0.], [ends[i + 1], 0.]], False)]
            parts += [('3 0 0 1 0', arc(radii[-1]), False), ('2 0 0 0 0', [[ends[-1], 0.], [1.3 * ends[-1], 0.]], False)]
            f, misfit, seconds = solved(parts, [(e, m) for _, e, m in layers[::-1]])
            told = ', '.join(f'to {out} wavelengths eps {e:.3g} mu {m:.3g}' for out, e, m in layers)
            tell(f'{number}: half sphere, metal to {r} wavelengths, coated {told}', f,
                 exact.half_sphere(a, [(WAVE * out, e, m) for out, e, m in layers], GHZ, LOOKS), misfit, seconds)
if kind == 'air':
    a, deep = float(opt.get('DOME', .025)) * WAVE, float(opt.get('DEEP', .03)) * WAVE
    under = np.vstack([arc(a), [[2. * a, 0.]]]) - [0., deep]
    f, misfit, seconds = solved([('4 0 0 1 0', under, False), ('3 0 0 1 0', [[0., 0.], [2. * a, 0.]], False)], [(complex(opt.get('EPS', 1)), 1 + 0j)])
    moved = np.exp(2j * 2. * np.pi / WAVE * deep * np.cos(np.radians(LOOKS)))
    with np.errstate(divide='ignore'):
        tell(f'metal half sphere, radius {a / WAVE:g} wavelengths, under a layer of eps {opt.get("EPS", 1)} {deep / WAVE:g} wavelengths deep', f, exact.half_sphere(a, [], GHZ, LOOKS) * moved, misfit, seconds)


def thickness(eps, index):
    """How thick a coating is that guides its first wave with this index."""
    across, beyond = np.sqrt(eps.real - index ** 2), np.sqrt(index ** 2 - 1.)
    return np.arctan(eps.real * beyond / across) / across * WAVE / (2. * np.pi)


if kind in ('weak', 'guided'):
    guided = [(6 - .06j, 1.5), (6 - .06j, 1.25), (3.1 - .09j, 1.5), (6 - .3j, 1.5)]
    cases = [(eps, 1 + 0j, thickness(eps, index), .1 * WAVE, .05, 0.) for eps, index in guided] if kind == 'guided' else [(8 - .5j, 1.5 - .8j, .001, .004, .05, 0.), (8 - .5j, 1.5 - .8j, .001, .004, 0., .05), (3 - .03j, 1 + 0j, .001, .008, .05, 0.),
             (4 - 1j, 1 + 0j, .0005, .010, .05, 0.), (12 - 3j, 3 - 2j, .0015, .006, .05, .05),
             (1.05 + 0j, 1 + 0j, .0018, .004, .05, 0.), (1.3 - .01j, 1 + 0j, .0018, .004, .05, 0.), (2 - .02j, 1 + 0j, .0018, .004, .05, 0.), (3 - .03j, 1 + 0j, .0018, .004, .05, 0.)]
    for number, (eps, mu, thick, radius, more_eps, more_mu) in enumerate(cases):
        if wanted is None or number in wanted:
            parts = [('4 0 0 2 0', [[0., -thick], [radius, -thick]], False), ('3 0 0 2 0', [[0., 0.], [radius, 0.]], False),
                     ('5 0 0 1 2', [[radius, 0.], [radius, -thick]], False), ('3 0 0 1 0', [[radius, 0.], [2 * radius, 0.]], False),
                     ('4 0 0 1 0', [[radius, -thick], [2 * radius, -thick]], False)]
            de, dm = eps * more_eps, mu * more_mu
            f, misfit, seconds = solved(parts, [(eps, mu), (eps + de, mu + dm)])
            z, w = np.polynomial.legendre.leggauss(12)
            z, w = thick * (z + 1) / 2, w * thick / 2
            q = 2. * 2. * np.pi / WAVE * np.sin(np.radians(LOOKS)) * radius
            disk = np.pi * radius ** 2 * np.where(q > 1e-9, 2. * j1(np.maximum(q, 1e-9)) / np.maximum(q, 1e-9), 1.)
            right = []
            for field in slab(eps, mu, thick):
                total = 0.
                for at, weight in zip(z, w):
                    e, h = field(at)
                    total = total + weight * (de * sum(x * x for x in e) - dm * sum(x * x for x in h))
                right.append((2. * np.pi / WAVE) ** 2 / (4. * np.pi) * disk * total)
            if kind == 'guided':
                limit = LIMIT[0] + LIMIT[1] * radius / WAVE
                print(f'guided wave of index {guided[number][1]}: GHOST would have', 'REFUSED it' if max(misfit['VV'], misfit['HH']) > limit else 'TAKEN it', f'(limit about {limit:.2f})')
            tell(f'{number}: plug of {1e3 * radius:g} mm radius in {1e3 * thick:g} mm of eps {eps:.3g} mu {mu:.3g}, {100 * more_eps:g}% more eps, {100 * more_mu:g}% more mu',
                 f, np.array(right), misfit, seconds)
