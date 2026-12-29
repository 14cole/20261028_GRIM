"""FREDDY: stack solver, mixing rules, design studies, files, and its pages inside GRIM."""
from probe_kit import Probe, point_targets
import csv
from dataclasses import replace
import itertools
import json
import re
import numpy as np

p = Probe('freddy', paths=('tools/FREDDY',))
EPS0, MU0, INCH = 8.854187817e-12, 4e-7 * np.pi, .0254
C0, ETA0 = 1 / np.sqrt(EPS0 * MU0), np.sqrt(MU0 / EPS0)
BAND, ANGLES, POLS = [float(f) for f in np.linspace(2, 18, 33)], (0., 35., 60., 80.), ('te', 'tm')


# --- independent truth ------------------------------------------------------
def fields(f_ghz, theta, pol, stack, backing='pec'):
    """Reflected and transmitted tangential E, solving every interface condition at once.

    The stack lists (ohms,) sheets and (eps, mu, meters) slabs from the incident
    side, for exp(+jwt). Unknowns are the reflected wave, two waves in each slab
    and the transmitted wave (over PEC, the wall current), so nothing is cascaded.
    """
    f = np.atleast_1d(np.asarray(f_ghz, float)) * 1e9
    k0, s, c = 2 * np.pi * f / C0, np.sin(np.radians(theta)), np.cos(np.radians(theta))
    y0 = (c if pol == 'te' else 1 / c) / ETA0
    slabs, sheets = [], [0.]
    for part in stack:
        if len(part) == 1:
            sheets[-1] = sheets[-1] + 1 / part[0]
            continue
        eps, mu, d = (np.asarray(v) + 0j for v in part)
        kz = k0 * np.sqrt(eps * mu - s**2)
        kz = np.where(kz.imag > 0, -kz, kz)
        slabs.append((kz / (k0 * mu * ETA0) if pol == 'te' else k0 * eps / (kz * ETA0), np.exp(-1j * kz * d)))
        sheets.append(0.)
    n = len(slabs)
    m, v = np.zeros((len(f), 2 * n + 2, 2 * n + 2), complex), np.zeros((len(f), 2 * n + 2), complex)
    for j in range(n + 1):
        e, h = 2 * j, 2 * j + 1                       # rows: continuity of E and of H
        if j == 0:
            m[:, e, 0], v[:, e] = 1, -1
            m[:, h, 0], v[:, h] = -y0 - sheets[0], -y0 + sheets[0]
        else:
            y, q = slabs[j - 1]
            m[:, e, e - 1], m[:, e, e] = q, 1
            m[:, h, e - 1], m[:, h, e] = (y - sheets[j]) * q, -y - sheets[j]
        if j == n:
            m[:, e, -1] = 0 if backing == 'pec' else -1
            m[:, h, -1] = -y0
        else:
            y, q = slabs[j]
            m[:, e, h], m[:, e, h + 1] = -1, -q
            m[:, h, h], m[:, h, h + 1] = -y, y * q
    x = np.linalg.solve(m, v[..., None])[..., 0]
    return x[:, 0], x[:, -1]


def db(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-15))


def phasor(level_db, phase_deg):
    return 10 ** (np.asarray(level_db) / 20) * np.exp(1j * np.radians(phase_deg))


def over_pec(f, angles, stacks):
    """PEC-backed reflection in dB of stacks of one kind, shaped [stack, polarization, angle, frequency]."""
    f = np.asarray(f, float)
    joined = [tuple(np.concatenate([np.broadcast_to(value, f.shape) for value in values]) for values in zip(*part))
              for part in zip(*stacks)]
    out = np.array([[db(fields(np.tile(f, len(stacks)), a, pol, joined)[0]) for a in angles] for pol in POLS])
    return np.moveaxis(out.reshape(2, len(angles), len(stacks), len(f)), 2, 0)


def grown(stack, thickness=1, eps=1, mu=1):
    """The stack with every slab scaled; sheets stay as they are."""
    return [part if len(part) == 1 else (part[0] * eps, part[1] * mu, part[2] * thickness) for part in stack]


def highest_inside(f, angles, stack, spread, backing='pec'):
    """Highest reflection of a stack anywhere inside its tolerances, shaped [polarization, angle, frequency].

    ``spread`` holds the tolerances of thickness, epsilon and mu, one scale for the whole stack. A grid
    of them, then ever smaller steps around the highest case of each point.
    """
    f = np.asarray(f, float)
    out = np.empty((2, len(angles), len(f)))

    def levels(k, a, pol, x):
        scale = 1 + x * np.asarray(spread)
        one = [tuple(np.full(len(x), np.broadcast_to(v, f.shape)[k]) for v in part) for part in stack]
        return db(fields(np.full(len(x), f[k]), a, pol, grown(one, *scale.T), backing)[0])

    axes = [np.linspace(-1, 1, 21) if width else [0.] for width in spread]
    grid = np.array(list(itertools.product(*axes)))
    for (i, pol), (j, a), k in itertools.product(enumerate(POLS), enumerate(angles), range(len(f))):
        level = levels(k, a, pol, grid)
        x, best, step = grid[level.argmax()], level.max(), .1
        around = np.array(list(itertools.product(*[(-1, 0, 1) if width else (0,) for width in spread])))
        while step > 1e-4:
            near = np.clip(x + step * around, -1, 1)
            level = levels(k, a, pol, near)
            if level.max() > best + 1e-12:
                x, best = near[level.argmax()], level.max()
            else:
                step /= 2
        out[i, j, k] = best
    return out


def reflection(z):
    return (np.asarray(z) - ETA0) / (np.asarray(z) + ETA0)


def close(name, got, truth, tolerance=1e-9):
    gap = float(np.max(np.abs(np.asarray(got) - np.asarray(truth))))
    p.check(name, gap <= tolerance, f'off by {gap:.3g}, allowed {tolerance:g}')


SEARCHED = (p.tree / 'tools/FREDDY/ibc/worst_case.py').exists()      # from UPD-221 on: the tolerances are searched


def searched(name, got, truth, tolerance=.02):
    """A search may stay a little below the highest reflection and is never above it. Before UPD-221 it is exact."""
    more = np.asarray(got) - np.asarray(truth)
    p.check(name, more.max() <= 1e-6 and more.min() >= -(tolerance if SEARCHED else 1e-9),
            f'{more.min():.3g} to {more.max():.3g} dB off, allowed {-tolerance:g} to 0')


# FREDDY's demo files hold these one-term Debye curves, high + strength / (1 + jf / relax), in GHz.
DEBYE = {'low_loss': ((2.1, .1, 20), None), 'high_permittivity': ((8, 2, 30), None),
         'lossy_dielectric': ((3, 7, 8), None), 'magnetic_loss': ((2.5, 1.5, 12), (1, 2, 6))}
DEMO_F = np.logspace(-3, 3, 481)


def debye(term, f):
    return np.ones(np.shape(f)) + 0j if term is None else term[0] + term[1] / (1 + 1j * np.asarray(f) / term[2])


def demo(name, f):
    """(eps, mu) of a demo file at f, read linearly between its rows."""
    return [np.interp(f, DEMO_F, debye(term, DEMO_F)) for term in DEBYE[name]]


def refused(name, action, record=True):
    """The suite must reject this input. Its message is recorded."""
    try:
        action()
    except Exception as error:
        p.check(f'refuses {name}', True)
        if record:
            p.text(f'refuses {name}', error)
    else:
        p.check(f'refuses {name}', False, 'accepted without an error')


# --- building stacks ----------------------------------------------------------
from ibc import compute as fc


def layers(stack):
    """FREDDY's loaded layers for a stack in the form fields() takes."""
    return [fc.LoadedLayer(0., False, 0., None, None, True, part[0]) if len(part) == 1 else
            fc.LoadedLayer(part[2], False, 0., fc.ConstantMaterial(complex(part[0]), complex(part[1])), None)
            for part in stack]


def layer(eps, mu=1, inches=.03, span=(None,) * 3, **more):
    """A constant-material layer. span = (least, most, step) makes its thickness a choice."""
    eps, mu = complex(eps), complex(mu)
    return fc.LayerConfig(inches, False, '', '', 0., material_source='constant',
                          constant_eps_real=eps.real, constant_eps_imag=eps.imag, constant_mu_real=mu.real,
                          constant_mu_imag=mu.imag, inv_t_min_in=span[0], inv_t_max_in=span[1],
                          inv_t_accuracy_in=span[2], **more)


def sheet(ohms, span=(None,) * 3, **more):
    return fc.LayerConfig(0., False, '', '', 0., is_sheet=True, sheet_resistance=ohms, inv_rs_min=span[0],
                          inv_rs_max=span[1], inv_rs_accuracy=span[2], **more)


def as_stack(configs, choice=()):
    """fields() form of constant-material layers; choice replaces each inches or ohms."""
    out = []
    for i, c in enumerate(configs):
        size = choice[i] if len(choice) else c.sheet_resistance if c.is_sheet else c.thickness_in
        out.append((size,) if c.is_sheet else (complex(c.constant_eps_real, c.constant_eps_imag),
                                               complex(c.constant_mu_real, c.constant_mu_imag), size * INCH))
    return out


# --- stack response -------------------------------------------------------------
STACKS = {
    'lossy slab': [(6 - 1.5j, 1, .003)],
    'magnetic slab': [(9 - .4j, 2.2 - 1.1j, .0015)],
    'sheets and slabs': [(377.,), (2.2 - .02j, 1, .0028), (800.,), (9 - .4j, 2.2 - 1.1j, .001), (4.2, 1, .006)],
    'lossless slabs': [(2.2, 1, .0025), (9.8, 1, .0013), (3.5, 1.5, .005)]}
with p.step('stack response'):
    for name, stack in STACKS.items():
        loaded = layers(stack)
        runs = [[fc.compute_angle_metrics_many(BAND, a, loaded, pol, return_arrays=True) for a in ANGLES]
                for pol in POLS]
        got = {key: np.array([[run[key] for run in row] for row in runs]) for key in (
            'metal_loss_db', 'metal_phase_deg', 'metal_absorption_db', 'air_loss_db', 'air_phase_deg',
            'air_absorption_db', 'insertion_loss_db', 'insertion_phase_deg')}
        for key, data in got.items():
            p.value(f'{name}: {key} [pol, angle, f]', data)
        truth = np.array([[[*fields(BAND, a, pol, stack)[:1], *fields(BAND, a, pol, stack, 'air')] for a in ANGLES]
                          for pol in POLS])
        pec, air, through = truth[:, :, 0], truth[:, :, 1], truth[:, :, 2]
        close(f'{name}: PEC-backed reflection', phasor(got['metal_loss_db'], got['metal_phase_deg']), pec)
        close(f'{name}: free-standing reflection', phasor(got['air_loss_db'], got['air_phase_deg']), air)
        close(f'{name}: transmission', phasor(got['insertion_loss_db'], got['insertion_phase_deg']), through)
        close(f'{name}: power absorbed over PEC', 10 ** (got['metal_absorption_db'] / 10), 1 - abs(pec)**2)
        close(f'{name}: power absorbed free-standing', 10 ** (got['air_absorption_db'] / 10),
              1 - abs(air)**2 - abs(through)**2)
        for backing, field in (('pec', pec), ('air', air)):
            z = fc.compute_stack_impedance_many(BAND, loaded, backing)
            p.value(f'{name}: surface impedance over {backing}', z)
            close(f'{name}: surface impedance over {backing}', reflection(z), field[0, 0])
        one = fc.compute_angle_metrics(BAND[7], 60., loaded, 'tm')
        close(f'{name}: single-point call', [one[key] for key in got], [data[1, 2, 7] for data in got.values()])
        close(f'{name}: reflection-only call', fc.compute_metal_loss_db_many(BAND, 35., loaded, 'te'),
              got['metal_loss_db'][0, 1])

with p.step('tolerance scale factors'):
    stack = STACKS['sheets and slabs']
    out = fc.compute_angle_metrics_many(BAND, 35., layers(stack), 'tm', thickness_scale=.93, eps_scale=1.08,
                                        mu_scale=.95)
    p.value('scaled stack: metal_loss_db', out['metal_loss_db'])
    close('scaled stack', phasor(out['metal_loss_db'], out['metal_phase_deg']), fields(BAND, 35., 'tm', grown(stack, .93, 1.08, .95))[0])

with p.step('measured tables and directional layers'):
    # A coarse table makes the interpolation between its rows matter.
    rows = np.array([1., 5., 11., 20.])
    eps0, eps90 = np.array([6 - 2j, 5 - 1.4j, 4 - 1j, 3.6 - .7j]), np.array([3 - .1j, 2.9 - .2j, 2.7 - .3j, 2.6 - .3j])
    mu0 = np.array([2 - .4j, 1.8 - .7j, 1.4 - .8j, 1.1 - .6j])

    def between(values):
        return np.interp(BAND, rows, values.real) + 1j * np.interp(BAND, rows, values.imag)

    def table(eps, mu):
        return fc.MaterialTable(rows.tolist(), eps.tolist(), (mu + np.zeros(4)).tolist())

    out = fc.compute_angle_metrics_many(BAND, 35., [fc.LoadedLayer(.002, False, 0., table(eps0, mu0), None)], 'te')
    p.value('tabulated slab: metal_loss_db', out['metal_loss_db'])
    close('tabulated slab', phasor(out['metal_loss_db'], out['metal_phase_deg']),
          fields(BAND, 35., 'te', [(between(eps0), between(mu0), .002)])[0])
    for axis, eps in ((0., eps0), (90., eps90)):
        slab = [fc.LoadedLayer(.002, True, axis, table(eps0, 1), table(eps90, 1))]
        for pol, theta in (('te', 0.), ('tm', 0.), ('te', 60.)):
            out = fc.compute_angle_metrics_many(BAND, theta, slab, pol)
            p.value(f'directional slab {axis:g} deg: air_loss_db, {pol} at {theta:g} deg', out['air_loss_db'])
            close(f'directional slab {axis:g} deg, {pol} at {theta:g} deg',
                  phasor(out['air_loss_db'], out['air_phase_deg']),
                  fields(BAND, theta, pol, [(between(eps), 1, .002)], 'air')[0])
    slab = [fc.LoadedLayer(.002, True, 0., table(eps0, 1), table(eps90, 1))]
    refused('oblique TM on a directional layer', lambda: fc.compute_angle_metrics_many(BAND, 30., slab, 'tm'))
    refused('a direction off the measured axes', lambda: fc.compute_angle_metrics_many(
        BAND, 0., [fc.LoadedLayer(.002, True, 45., table(eps0, 1), table(eps90, 1))], 'te'))
    refused('a sweep past the end of the table', lambda: fc.compute_stack_impedance_many([2., 25.], slab, 'pec'))
    # The two in-plane tables say nothing about the permeability along the normal, which oblique TE needs.
    try:
        out = fc.compute_angle_metrics_many(BAND, 60., [fc.LoadedLayer(.002, True, 0., table(eps0, mu0),
                                                                       table(eps90, 1))], 'te')
        answer = f"answers {out['metal_loss_db'][16]:.3f} dB at 10 GHz"
    except ValueError as error:
        answer = f'refused: {error}'
    p.value('directional magnetic slab answers oblique TE', answer.startswith('answers'))
    p.text('directional magnetic slab at oblique TE', answer)

with p.step('closed-form limits'):
    at, wave = [10.], C0 / 10e9

    def solve(stack, theta=0., pol='te', f=at):
        out = fc.compute_angle_metrics_many(f, theta, layers(stack), pol, return_arrays=True)
        return tuple(phasor(out[f'{key}_loss_db'], out[f'{key}_phase_deg']) for key in ('metal', 'air', 'insertion'))

    _, air, through = solve([(4.2, 1, wave / 2 / 4.2**.5)])
    close('half-wave window reflects nothing', air, 0, 1e-12)
    close('half-wave window passes everything, inverted', through, -1, 1e-12)
    close('quarter-wave window', solve([(4.2, 1, wave / 4 / 4.2**.5)])[1], (1 - 4.2) / (1 + 4.2), 1e-12)
    screen = [(ETA0,), (1, 1, wave / 4)]
    sweep = np.linspace(4, 16, 25)
    cot = 1 / np.tan(np.pi / 2 * sweep / 10)
    p.value('Salisbury screen: reflection', db(solve(screen, f=sweep.tolist())[0])[sweep != 10])
    close('Salisbury screen', solve(screen, f=sweep.tolist())[0], 1j * cot / (2 - 1j * cot), 1e-12)
    k = 2 * np.pi / wave
    close('matched absorber', solve([(3 - .5j, 3 - .5j, .004)])[0], -np.exp(-2j * k * (3 - .5j) * .004), 1e-12)
    brewster = np.degrees(np.arctan(4.2**.5))
    close('TM at the Brewster angle', solve([(4.2, 1, .0037)], brewster, 'tm')[1], 0, 1e-12)
    p.check('TE has no Brewster angle', abs(solve([(4.2, 1, .0037)], brewster, 'te')[1][0]) > .3)
    stack = STACKS['sheets and slabs']
    for pol, theta in itertools.product(POLS, ANGLES):
        close(f'transmission is reciprocal, {pol} at {theta:g} deg', solve(stack, theta, pol, BAND)[2],
              solve(stack[::-1], theta, pol, BAND)[2], 1e-12)
        _, air, through = solve(STACKS['lossless slabs'], theta, pol, BAND)
        close(f'lossless power balance, {pol} at {theta:g} deg', abs(air)**2 + abs(through)**2, 1, 1e-12)
    # Near grazing incidence, rounding can put the absorbed power of a lossless stack a hair below zero.
    glass = [(7.8, 1, .002), (11., 3.1, .002), (3.6, 1.1, .031), (8.2, 4., .01), (13.1, 4.6, .03), (26.9, 1, .021)]
    try:
        solve(glass, 89.99, f=np.linspace(1, 40, 200).tolist())
        answered = True
    except ValueError:
        answered = False
    p.value('lossless stack at 89.99 deg is answered', answered)

# --- mixing -------------------------------------------------------------------
RULES = ('linear', 'harmonic', 'log', 'looyenga', 'maxwell-garnett', 'bruggeman')


def mixed(rule, a, b, share):
    """Textbook effective property of a two-part mix; b fills the given volume share of host a."""
    if rule == 'linear':
        return (1 - share) * a + share * b
    if rule == 'harmonic':
        return 1 / ((1 - share) / a + share / b)
    if rule == 'log':
        return np.exp((1 - share) * np.log(a) + share * np.log(b))
    if rule == 'looyenga':
        return ((1 - share) * a ** (1 / 3) + share * b ** (1 / 3)) ** 3
    if rule == 'maxwell-garnett':
        return a * (2 * a + b + 2 * share * (b - a)) / (2 * a + b - share * (b - a))
    half = ((2 - 3 * share) * a + (3 * share - 1) * b) / 4
    root = half + np.sqrt(half**2 + a * b / 2)
    return np.where(root.imag > 1e-12, half - np.sqrt(half**2 + a * b / 2), root)


def blend(rule, parts, *constituents):
    """FREDDY's mix of (eps, mu) columns sampled at mix_f."""
    return fc.mix_material_tables([fc.MixComponent(fc.MaterialTable(mix_f.tolist(), e.tolist(), m.tolist()), part)
                                   for (e, m), part in zip(constituents, parts)], rule, mix_f.tolist())


mix_f = np.linspace(2, 18, 9)
flat = np.ones(9) + 0j
host = (2.1 + .3 / (1 + 1j * mix_f / 20), flat)
filler = (4 + 9 / (1 + 1j * mix_f / 8), 1 + 1.8 / (1 + 1j * mix_f / 6))
SHARES = (.1, .35, .7)
with p.step('mixing rules'):
    for rule in RULES:
        tables = [blend(rule, (100 * (1 - s), 100 * s), host, filler) for s in SHARES]
        for i, name in enumerate(('eps', 'mu')):
            got = np.array([t.eps_r if name == 'eps' else t.mu_r for t in tables])
            p.value(f'{rule} mix: {name} [filler share, f]', got)
            # A series laminate is a rule for the field across the layers, so its permeability is judged below.
            if (rule, name) != ('harmonic', 'mu'):
                close(f'{rule} mix: {name}', got, [mixed(rule, host[i], filler[i], s) for s in SHARES])
        p.text(f'{rule} mix: advice at 40 % filler', ' '.join(fc.mix_model_advisories(rule, [.6, .4])))
    third = (7 * flat - .2j, flat)
    three = {rule: np.array(blend(rule, (50, 30, 20), host, filler, third).eps_r)
             for rule in ('maxwell-garnett', 'bruggeman')}
    for rule, got in three.items():
        p.value(f'{rule} mix of three: eps', got)
    parts = list(zip((.5, .3, .2), (host[0], filler[0], third[0])))
    close('bruggeman mix of three', sum(s * (z - three['bruggeman']) / (z + 2 * three['bruggeman']) for s, z in parts),
          0)
    pull = sum(s * (z - host[0]) / (z + 2 * host[0]) for s, z in parts[1:])
    close('maxwell-garnett mix of three', three['maxwell-garnett'], host[0] * (1 + 2 * pull) / (1 - pull))
    few = 1e-4
    for rule in ('maxwell-garnett', 'bruggeman'):
        close(f'{rule} dilute limit', blend(rule, (1 - few, few), host, filler).eps_r,
              host[0] * (1 + 3 * few * (filler[0] - host[0]) / (filler[0] + 2 * host[0])), 1e-6)
    share = [.6, .4]
    p.value('weight shares and density', [*fc.weight_fractions_from_volume(share, [1.1, 4.5]),
                                          fc.blend_density_gcc(share, [1.1, 4.5])])
    close('weight shares', fc.weight_fractions_from_volume(share, [1.1, 4.5]), np.array([.66, 1.8]) / 2.46, 1e-14)
    refused('a Maxwell-Garnett mix without a host', lambda: blend('maxwell-garnett', (0, 100), host, filler))
    refused('a logarithmic mix of a metal-like part', lambda: blend('log', (50, 50), host, (-3 * flat, flat)))

with p.step('mixing rules against real laminates'):
    # 40 periods of two thin layers, compared with one slab of FREDDY's blended properties.
    # Half a host layer at each face makes the stack symmetric, so the error falls with the period squared.
    count, period, weights = 40, .004 / 40, (.4, .6)
    fine = [(*host, weights[0] * period / 2), (*filler, weights[1] * period),
            *[(*host, weights[0] * period), (*filler, weights[1] * period)] * (count - 1),
            (*host, weights[0] * period / 2)]
    parallel, series = (blend(rule, weights, host, filler) for rule in ('linear', 'harmonic'))
    slab = [(np.array(parallel.eps_r), np.array(parallel.mu_r), count * period)]
    close('parallel rule is a laminate at broadside, over PEC', fields(mix_f, 0., 'te', slab)[0],
          fields(mix_f, 0., 'te', fine)[0], 2e-4)
    close('parallel rule is a laminate at broadside, free-standing', fields(mix_f, 0., 'te', slab, 'air'),
          fields(mix_f, 0., 'te', fine, 'air'), 2e-4)
    # TM at an angle also needs eps along the normal, where the series rule holds.
    calm = [(e, 1, d) for e, _, d in fine]
    ex, ez = np.array(parallel.eps_r), np.array(series.eps_r)
    k0, s = 2 * np.pi * mix_f * 1e9 / C0, np.sin(np.radians(60))
    kz = k0 * np.sqrt(ex * (1 - s**2 / ez))
    kz = np.where(kz.imag > 0, -kz, kz)
    z = 1j * kz / (k0 * ex) * np.tan(kz * count * period)
    close('series rule is the normal permittivity of a laminate', (z - .5) / (z + .5),
          fields(mix_f, 60., 'tm', calm)[0], 2e-4)

    def along(n2, f, a, b):
        """Exact dispersion of a wave running along the layers with E across them; zero at the true n squared."""
        k = 2 * np.pi * f * 1e9 / C0
        (ka, za, da), (kb, zb, db_) = [(k * np.sqrt(e * m - n2 + 0j), np.sqrt(e * m - n2 + 0j) / e, w * period)
                                       for (e, m), w in ((a, weights[0]), (b, weights[1]))]
        return 1 - np.cos(ka * da) * np.cos(kb * db_) + (za / zb + zb / za) / 2 * np.sin(ka * da) * np.sin(kb * db_)

    error = []
    for i, f in enumerate(mix_f):
        ends = (host[0][i], host[1][i]), (filler[0][i], filler[1][i])
        x0 = got = series.eps_r[i] * series.mu_r[i]
        x1 = x0 * 1.01
        for _ in range(30):                            # secant iterations to the exact root
            g0, g1 = along(x0, f, *ends), along(x1, f, *ends)
            if g1 == g0:
                break
            x0, x1 = x1, x1 - g1 * (x1 - x0) / (g1 - g0)
        error.append(100 * abs(got / x1 - 1))
    p.value('series rule: error in index squared along magnetic layers, %', np.round(error, 3))

# --- design studies -------------------------------------------------------------
from ibc.robust_design import load_design, verify_candidates
from ibc.thickness_envelopes import export_envelope_files, run_thickness_envelopes
from ibc.tolerance_analysis import PreparedStudy, parameters_from_layers, sampled_deviations
try:
    from ibc.tolerance_analysis import run_tolerance_study
    from ibc.tolerance_config import ENVELOPE_MODE
except ImportError:                                    # UPD-178 removed the study behind these two
    run_tolerance_study, ENVELOPE_MODE = None, ''


def fits(kind, **entries):
    """The entries that this version of a request knows."""
    return kind(**{name: value for name, value in entries.items() if name in kind.__dataclass_fields__})


off = fc.UncertaintyConfig(False, 0, 0, 0)
# A real absorber (sheet between two layers) that just meets the target, so studies have passes and failures.
TARGET, STUDY_F, STUDY_A = -14., [8 + .625 * i for i in range(9)], [0., 40.]
sweep = dict(f_start=8, f_stop=13, f_step=.625, a_start=0, a_stop=40, a_step=40, polarization='Both', target=TARGET)

with p.step('thickness envelopes'):
    design = [layer(2.5 - .05j, inches=.18, span=(.15, .205, .015)), sheet(250.),
              layer(5 - 1.2j, inches=.115, span=(.1, .12, .01))]
    result = run_thickness_envelopes(load_design(design), design, dict(sweep, mode=ENVELOPE_MODE))
    first, last = [.15, .165, .18, .195], [.1, .11, .12]        # an off-step maximum is left out
    for name, panel, choices in (
            ('layer 1', result['panels'][0], [(t, 250., .115) for t in first]),
            ('layer 3', result['panels'][1], [(.18, 250., t) for t in last]),
            ('all layers', result['panels'][2], [(a, 250., b) for a in first for b in last])):
        every = over_pec(STUDY_F, STUDY_A, [as_stack(design, c) for c in choices])
        peaks = every.reshape(len(choices), -1).max(1)
        for end, picked in (('min', every.argmin(0)), ('max', every.argmax(0))):
            p.value(f'{name} varied: {end} reflection [pol, angle, f]', panel[f'{end}_db'])
            close(f'{name} varied: {end} reflection', panel[f'{end}_db'], getattr(every, end)(0))
            p.check(f'{name} varied: stack behind each {end}', np.array_equal(panel[f'{end}_case_index'], picked))
        p.value(f'{name} varied: passing, best and worst margin, loss', [
            panel['passing_cases'], panel['best_stack']['margin_db'], panel['worst_stack']['margin_db'],
            panel['margin_loss_db']])
        close(f'{name} varied: passing, best and worst peak',
              [panel['passing_cases'], panel['best_stack']['worst_reflection_db'],
               panel['worst_stack']['worst_reflection_db']], [(peaks <= TARGET).sum(), peaks.min(), peaks.max()])
        p.value(f'{name} varied: best and worst stack', [panel[k]['thicknesses_in'] for k in ('best_stack', 'worst_stack')])
        close(f'{name} varied: best and worst stack',
              [np.delete(panel[k]['thicknesses_in'], 1) for k in ('best_stack', 'worst_stack')],
              [np.delete(choices[i], 1) for i in (peaks.argmin(), peaks.argmax())], 1e-12)
    files = export_envelope_files(p.work / 'envelope.csv', result)
    p.text('envelope files', ' '.join(f.name for f in files))
    table = [row for f in files for row in csv.DictReader(f.read_text(encoding='utf-8-sig').splitlines())]
    p.text('envelope file columns', ','.join(table[0]))
    exported = np.array([[float(row[k]) for k in ('incidence_deg', 'frequency_ghz', 'nominal_reflection_db',
                                                  'minimum_reflection_db', 'maximum_reflection_db')]
                         for row in table if row['case'].startswith('All')])
    nominal = over_pec(STUDY_F, STUDY_A, [as_stack(design)])
    grid = np.array([(a, f) for _ in POLS for a in STUDY_A for f in STUDY_F])
    close('envelope file rows', exported, np.column_stack([grid, nominal.ravel(), every.min(0).ravel(),
                                                           every.max(0).ravel()]))

TOLERANCES = [(0, 'thickness', 8, '%'), (0, 'eps_real', .2, 'Absolute'), (1, 'sheet_resistance', 10, '%'),
              (2, 'eps_imag', 20, '%'), (2, 'mu_real', 5, '%')]
absorber = [layer(2.5 - .05j, inches=.175), sheet(250.), layer(5 - 1.2j, 1.3 - .4j, inches=.1)]
toleranced = [replace(c, tolerances={}) for c in absorber]
for index, key, bound, units in TOLERANCES:
    toleranced[index].tolerances[key] = dict(bound=bound, units=units)
toleranced[0].tolerances['eps_real'].update(distribution='Truncated normal (±3σ)', group='batch', loading=.8)
toleranced[2].tolerances['mu_real'].update(distribution='Truncated normal (±3σ)', group='batch', loading=.5)


def moved(offsets):
    """The toleranced stack with each quantity moved by its share (-1 to 1) of the bound."""
    parts = [list(part) for part in as_stack(toleranced)]
    for (index, key, bound, units), offset in zip(TOLERANCES, offsets):
        at = {'thickness': 2, 'sheet_resistance': 0, 'eps_real': 0, 'eps_imag': 0, 'mu_real': 1}[key]
        now, turn = parts[index][at], 1j if key.endswith('imag') else 1
        nominal = now.imag if key.endswith('imag') else np.real(now)
        step = bound * (INCH if key == 'thickness' else 1) if units == 'Absolute' else bound / 100 * abs(nominal)
        parts[index][at] = now + turn * offset * step
    return parts


def margins(rows):
    return TARGET - over_pec(STUDY_F, STUDY_A, [moved(offsets) for offsets in rows]).max((1, 2, 3))


with p.step('tolerance study'):
    params = parameters_from_layers(toleranced)
    if run_tolerance_study is None:                    # its prepared stack is what Inverse Design still uses
        ready = PreparedStudy(load_design(toleranced), STUDY_F, STUDY_A, list(POLS), params)
        peak = lambda rows: [TARGET - np.max(ready.response(row)) for row in rows]
        drawn = np.vstack([batch for seed in (7, 8) for batch in sampled_deviations(params, 64, seed)])
        every = np.array([ready.response(row) for row in drawn])
        result = dict(nominal_reflection_db=ready.response(np.zeros(5)), trial_margins_db=peak(drawn),
                      sensitivities=[dict(label=one.label, margins_db=peak([row * offset for offset in (-1, -.5, 0, .5, 1)]))
                                     for one, row in zip(params, np.eye(5))],
                      failure_counts=(every > TARGET).sum(0))
        result['pass_fraction_pct'] = 100 * np.mean(np.array(result['trial_margins_db']) >= 0)
    else:
        setup = dict(sweep, mode='Sensitivity + statistical trials', points=5, samples=64, seed=7, repeats=2)
        result = run_tolerance_study(load_design(toleranced), toleranced, setup)
    p.value('tolerance study: nominal reflection [pol, angle, f]', result['nominal_reflection_db'])
    close('tolerance study: nominal reflection', result['nominal_reflection_db'],
          over_pec(STUDY_F, STUDY_A, [as_stack(toleranced)])[0])
    p.text('tolerance study: parameters', ', '.join(row['label'] for row in result['sensitivities']))
    p.value('tolerance study: one-at-a-time margins [parameter, offset]',
            [row['margins_db'] for row in result['sensitivities']])
    close('tolerance study: one-at-a-time margins', [row['margins_db'] for row in result['sensitivities']],
          [margins([row * offset for offset in (-1, -.5, 0, .5, 1)]) for row in np.eye(5)])
    offsets = np.vstack([batch for seed in (7, 8) for batch in sampled_deviations(params, 64, seed)])
    trials = margins(offsets)
    p.value('tolerance study: trial margins', result['trial_margins_db'])
    close('tolerance study: trial margins', result['trial_margins_db'], trials)
    p.value('tolerance study: passing share, %', result['pass_fraction_pct'])
    close('tolerance study: passing share', result['pass_fraction_pct'], 100 * np.mean(trials >= 0), 1e-12)
    p.value('tolerance study: failures at each point', result['failure_counts'])
    many = np.vstack(list(sampled_deviations(params, 4096, 3)))
    # Uniform on (-1, 1); normal cut at three sigma; two members of a group share loading .8 * .5.
    close('tolerance draws: spread', many.std(0), [3**-.5, .98658 / 3, 3**-.5, 3**-.5, .98658 / 3], .004)
    close('tolerance draws: correlation within the group', np.corrcoef(many[:, 1], many[:, 4])[0, 1], .4, .02)
    p.check('tolerance draws stay within bounds', abs(many).max() <= 1)

with p.step('robust verification'):
    def candidate(configs):
        return fc.InverseCandidate(0, 0, 0, 0, 0, [c.thickness_in for c in configs], [''] * len(configs),
                                   [c.sheet_resistance for c in configs])

    effort = dict(samples=16, seed=1, repeats=2, levels=2)
    shared = fc.UncertaintyConfig(True, 5, 3, 4)
    for name, configs, spread in (('shared scales', absorber, shared), ('per-layer bounds', toleranced, off)):
        # The largest reflection lies between these two frequencies, so refinement has to find it.
        report = verify_candidates(configs, [candidate(configs)], [9.25, 11.75], [0., 20.], 'both', spread, TARGET,
                                   effort)
        row = report['candidates'][0]
        history, worst = row['refinement_history'], row['worst_condition']
        p.value(f'verification, {name}: frequencies, angles, cases, worst dB at each level',
                [[h[k] for k in ('frequencies', 'angles', 'cases', 'worst_reflection_db')] for h in history])
        p.value(f'verification, {name}: margin, change, stable', [row['worst_margin_db'], row['last_change_db'],
                                                                   row['sampled_stable']])
        p.value(f'verification, {name}: worst case', [worst['frequency_ghz'], worst['angle_deg'],
                                                      worst['polarization'] == 'tm', *worst['deviations_or_scales']])
        case = worst['deviations_or_scales']
        stack = moved(case) if name == 'per-layer bounds' else grown(as_stack(absorber), *case)
        close(f'verification, {name}: worst margin', row['worst_margin_db'],
              TARGET - db(fields(worst['frequency_ghz'], worst['angle_deg'], worst['polarization'], stack)[0]))
        if row['yield_estimate']:
            p.value(f'verification, {name}: passing share of each repeat, %', row['yield_estimate']['repeat_pass_pct'])
    # A verification that is small in fact: five designs, one tolerance case, no per-layer bounds.
    try:
        verify_candidates(absorber, [candidate(absorber)] * 5, BAND, list(np.arange(0, 61, 5.)), 'both', off, TARGET)
        answer = 'verified'
    except ValueError as error:
        answer = f'refused: {error}'
    p.value('five designs without tolerances can be verified', answer == 'verified')
    p.text('verification of five designs without tolerances', answer)

# --- searches -------------------------------------------------------------------
from ibc import design_search
from ibc.design_search import InverseSearchRequest, MixSearchRequest, run_inverse_search, run_mix_search
from ibc.inverse_grid import DesignGrid
from ibc.search_checkpoint import load_checkpoint, save_checkpoint
from ibc.ui_options import (INVERSE_SCORE_MODE_OPTIONS, MIX_OBJECTIVE_OPTIONS, MIX_PERFORMANCE_SPEC_BY_LABEL,
                            MIX_PROP_SOURCE_OPTIONS, MIX_SCORE_MODE_OPTIONS)

SEARCH_F, SEARCH_A = [8., 9.5, 11., 12.5], [0., 40.]
choices = [layer(2.5 - .05j, inches=.18, span=(.165, .195, .015)), sheet(250., span=(200., 300., 100.)),
           layer(5 - 1.2j, inches=.12, span=(.11, .13, .01))]


def search(mode, spread, checkpoint=None, stop=lambda: False, progress=lambda *_: None, stack=choices, target=-12.):
    """Run FREDDY's design search as its page does."""
    def score(*values, **named):
        return design_search.score_inverse_candidate(*values, stop_requested=lambda: False, statistics=lambda x: (
            sum(x) / len(x), min(x), max(x)), **named)

    request = fits(InverseSearchRequest, layer_snapshot=stack, target_freqs=SEARCH_F, target_angles=SEARCH_A,
                   wave_pol='both', uncertainty_cfg=spread, score_mode=mode, checkpoint=checkpoint,
                   grid=DesignGrid(stack), top_n=5, target_freq_desc='band', a_start=0., a_stop=40.,
                   numpy_available=True, requirement_db=target, robust_setup=dict(samples=16, seed=3))
    more = dict(score_candidate=score) if hasattr(design_search, 'score_inverse_candidate') else {}   # up to UPD-177
    return run_inverse_search(request, stop_requested=stop, progress=progress, **more)


with p.step('inverse design'):
    spread = fc.UncertaintyConfig(True, 6, 4, 0)
    # The sampled cases of shared tolerances: box corners, and nine steps along each axis.
    ladder = np.linspace(-1, 1, 9)
    scales = {(1 + .06 * a, 1 + .04 * b) for a, b in [*itertools.product((-1, 1), repeat=2), *((x, 0) for x in ladder),
                                                      *((0, x) for x in ladder)]}
    designs = list(itertools.product([.165, .18, .195], [200., 300.], [.11, .12, .13]))
    every = over_pec(SEARCH_F, SEARCH_A, [grown(as_stack(choices, d), t, e) for d in designs for t, e in sorted(scales)])
    every = every.reshape(len(designs), len(scales), 2, 2, 4)              # [design, case, pol, angle, f]
    means = every.mean((2, 3, 4))
    for mode, truth in zip(INVERSE_SCORE_MODE_OPTIONS, (means.max(1), means.mean(1), every.max((1, 2, 3, 4)) + 12)):
        (found, message, _, samples), done = search(mode, spread)
        scores = np.array(done['score_rows']).reshape(-1, 5)
        p.value(f'inverse, {mode}: scores [design, kind]', scores)
        close(f'inverse, {mode}: scores', scores[:, 0], truth)
        best = np.argsort(truth, kind='stable')[:5]
        p.value(f'inverse, {mode}: best designs', [[c.thickness_in[0], c.sheet_resistance_ohm[1], c.thickness_in[2]]
                                                   for c in found])
        close(f'inverse, {mode}: best designs', [[c.thickness_in[0], c.sheet_resistance_ohm[1], c.thickness_in[2]]
                                                 for c in found], [designs[i] for i in best], 1e-12)
        close(f'inverse, {mode}: curves of the best design', np.sort(samples[0], 1),
              np.sort(every[best[0]].max(1).reshape(-1, 4).T, 1))
        p.text(f'inverse, {mode}: summary', message)
    full = scores
    seen = []
    (_, message, _, _), part = search(mode, spread, stop=lambda: len(seen) > 6, progress=lambda *step: seen.append(step))
    p.value('inverse: designs scored when stopped after 7', part['next_index'])
    save_checkpoint(p.work / 'search.freddy', part)
    (_, _, _, _), done = search(mode, spread, checkpoint=load_checkpoint(p.work / 'search.freddy'))
    close('inverse: a stopped search resumes to the same scores', np.array(done['score_rows']).reshape(-1, 5), full)
    refused('resuming with a changed tolerance', lambda: search(
        mode, fc.UncertaintyConfig(True, 5, 4, 0), checkpoint=load_checkpoint(p.work / 'search.freddy')))
    data = bytearray((p.work / 'search.freddy').read_bytes())
    data[data.index(b'scores.f64le') + 40] ^= 1
    (p.work / 'damaged.freddy').write_bytes(data)
    refused('a damaged checkpoint', lambda: load_checkpoint(p.work / 'damaged.freddy'), record=False)

    varied = [replace(c, tolerances={}) for c in choices]
    varied[0].tolerances['thickness'] = dict(bound=5, units='%')
    varied[2].tolerances['eps_real'] = dict(bound=10, units='%')
    for mode in INVERSE_SCORE_MODE_OPTIONS[3:]:
        (found, message, _, _), done = search(mode, off, stack=varied)
        p.value(f'inverse, {mode}: scores [design, kind]', np.array(done['score_rows']).reshape(-1, 5))
        p.value(f'inverse, {mode}: best designs', [[c.thickness_in[0], c.sheet_resistance_ohm[1], c.thickness_in[2]]
                                                   for c in found])
    # Over PEC a lossless stack reflects 0 dB, so a 0 dB requirement is met exactly.
    lossless = [layer(3, inches=.02, span=(.02, .04, .01)), layer(7, inches=.02)]
    _, done = search(INVERSE_SCORE_MODE_OPTIONS[2], off, stack=lossless, target=0.)
    gaps = np.array(done['score_rows']).reshape(-1, 5)[:, 0]
    close('inverse: gap of a lossless stack to 0 dB', gaps, 0, 1e-9)
    p.value('inverse: lossless designs that meet 0 dB', np.sum(gaps <= 0))

with p.step('recipe searches'):
    files = {name: str(p.tree / 'tools/FREDDY/materials' / f'demo_{name}.csv') for name in ('low_loss', 'lossy_dielectric')}
    wanted_f = [float(f) for f in np.arange(8, 12.1, .5)]
    low, lossy = (demo(name, wanted_f)[0] for name in files)
    wanted = mixed('bruggeman', low, lossy, .37)

    def recipes(**changes):
        base = dict(uncertainty_cfg=off, comp_snapshot=[dict(file=files['low_loss'], parts=50., density=1.1),
                                                        dict(file=files['lossy_dielectric'], parts=50., density=2.4)],
                    target_freqs=wanted_f, rule_norm='bruggeman', property_mode=True, performance_mode=False,
                    target=dict(freqs=wanted_f, eps=wanted.tolist(), mu=[1 + 0j] * 9, w_eps=1., w_mu=1.),
                    thickness_in=.12, performance_config=None, score_mode=MIX_SCORE_MODE_OPTIONS[0], search_seed=11,
                    lower=[0., 0.], upper=[1., 1.], max_evals=40, top_n=3, refine=True, prop_desc='eps and mu',
                    target_desc='8-12 GHz', numpy_available=True)
        return run_mix_search(fits(MixSearchRequest, **{**base, **changes}))

    found, plots, message = recipes()
    p.value('recipe for target properties: share, error %, density', [found[0].fractions[1], found[0].score_db,
                                                                       found[0].density_gcc])
    close('recipe for target properties finds the mix that made them', found[0].fractions[1], .37, 1e-4)
    p.value('recipe for target properties: blended eps', np.array(plots[0]['eps_re']) + 1j * np.array(plots[0]['eps_im']))
    p.text('recipe for target properties: summary', message)
    spec = next(s for s in MIX_PERFORMANCE_SPEC_BY_LABEL.values() if s['metric_key'] == 'metal_absorption_db')
    goal = dict(spec, target=70., angles=[0., 30.], wave_pol='tm')
    found, plots, message = recipes(property_mode=False, performance_mode=True, target=None, performance_config=goal,
                                    uncertainty_cfg=fc.UncertaintyConfig(True, 4, 0, 0), refine=False)
    p.value('recipe for absorption: shares', [c.fractions for c in found])
    p.value('recipe for absorption: worst and nominal shortfall, %', [[c.worst_mean_db, c.nominal_mean_db] for c in found])
    eps = mixed('bruggeman', low, lossy, found[0].fractions[1])
    absorbed = np.array([[100 * (1 - abs(fields(wanted_f, a, 'tm', [(eps, 1, .12 * INCH * t)])[0])**2)
                          for a in (0., 30.)] for t in 1 + .04 * ladder])
    close('recipe for absorption: worst and nominal shortfall', [found[0].worst_mean_db, found[0].nominal_mean_db],
          [70 - absorbed.min(), 70 - absorbed[4].min()], 1e-6)
    p.text('recipe for absorption: summary', message)

# --- impedance files ------------------------------------------------------------
from ibc.batch import export_pec_ibc_thickness_batch, plan_ibc_thickness_batch
from ibc.ghost_coating import assess_scalar_coating, coating_report_text
from ibc.uncertainty import impedance_envelope


def read_csv(path):
    """Comment lines, header line and numbers of an exported file."""
    lines = path.read_text(encoding='utf-8-sig').splitlines()     # reports have the mark for Excel
    data = [line for line in lines if not line.startswith('#')]
    return [line for line in lines if line.startswith('#')], data[0], np.array(list(csv.reader(data[1:])), float)


def impedance_file(name, path, stack, f_ghz):
    """Check an exported impedance file against the field solution of stack(f).

    The file may hold more rows than were asked for. A solver that reads it
    interpolates R and X between them, so the error made there is recorded.
    """
    _, header, data = read_csv(path)
    p.text(f'{name}: header', header)
    p.value(f'{name}: rows', len(data))
    f, z = data[:, 0] / 1e9, data[:, 1] + 1j * data[:, 2]
    near = np.abs(f[:, None] - f_ghz).argmin(0)
    p.value(f'{name}: impedance at the requested frequencies', z[near])
    close(f'{name}: requested frequencies in Hz, in order', f[near], f_ghz)
    p.check(f'{name}: frequencies rise', np.all(np.diff(f) > 0))
    close(f'{name}: impedance', reflection(z), fields(f, 0., 'te', stack(f))[0])
    fine = np.linspace(f[0], f[-1], 2001)
    between = np.interp(fine, f, z.real) + 1j * np.interp(fine, f, z.imag)
    p.value(f'{name}: worst reflection error between rows',
            round(float(abs(reflection(between) - fields(fine, 0., 'te', stack(fine))[0]).max()), 4))


resonant = [(3 - .03j, 1, .005), (6 - 1.5j, 1.3 - .3j, .001)]
with p.step('impedance batch files'):
    for unit, first, last, step, meters in (('in', '.1', '.21', '.05', INCH), ('mm', '1.5', '4', '1.25', .001)):
        (p.work / unit).mkdir()
        plan = plan_ibc_thickness_batch(p.work / unit, 'coat', first, last, step, unit)
        p.text(f'batch in {unit}: files', ' '.join(item.path.name for item in plan))
        p.value(f'batch in {unit}: thicknesses', [float(item.thickness_value) for item in plan])
        close(f'batch in {unit}: thicknesses', [float(item.thickness_value) for item in plan],
              float(first) + np.arange(3) * float(step), 1e-12)
        export_pec_ibc_thickness_batch(plan, layers(resonant), 0, BAND)
        for item in plan:
            stack = [(3 - .03j, 1, float(item.thickness_value) * meters), resonant[1]]
            impedance_file(f'batch file {item.path.name}', item.path, lambda f: stack, BAND)
    refused('a batch of zero thickness', lambda: plan_ibc_thickness_batch(p.work, 'coat', '0', '1', '.5', 'mm'))
    refused('a batch over a resistive sheet', lambda: export_pec_ibc_thickness_batch(
        plan, layers([(377.,), resonant[1]]), 0, BAND))

with p.step('impedance tolerance envelope'):
    spread, f = fc.UncertaintyConfig(True, 5, 4, 3), BAND[::4]
    for backing in ('pec', 'air'):
        got = impedance_envelope(f, layers(resonant), backing, spread)
        bounds = np.array([got['impedance_bounds'][k] for k in ('real_min', 'real_max', 'imag_min', 'imag_max')]
                          + list(got['reflection_bounds']))
        p.value(f'tolerance envelope over {backing}: R, X and reflection bounds', bounds)
        # Dense sampling along each axis, plus the corners of the box.
        axis = np.linspace(-1, 1, 801)
        cases = [np.eye(3)[i] * x for i in range(3) for x in axis] + list(itertools.product((-1., 1.), repeat=3))
        t, e, m = (1 + np.array(cases) * [.05, .04, .03]).T[:, :, None]
        every = np.repeat(np.array(f)[None], len(cases), 0)
        stack = [(eps * np.broadcast_to(e, every.shape).ravel(), mu * np.broadcast_to(m, every.shape).ravel(),
                  d * np.broadcast_to(t, every.shape).ravel()) for eps, mu, d in resonant]
        gamma = fields(every.ravel(), 0., 'te', stack, backing)[0].reshape(every.shape)
        z = ETA0 * (1 + gamma) / (1 - gamma)
        truth = np.array([z.real.min(0), z.real.max(0), z.imag.min(0), z.imag.max(0), db(gamma).min(0),
                          db(gamma).max(0)])
        if SEARCHED:                                   # the stack that reflects most can widen every bound a little
            size = abs(truth).max(1)[:, None]
            wider = (bounds - truth) * np.array([-1, 1, -1, 1, -1, 1])[:, None] / size
            p.check(f'tolerance envelope over {backing}: no narrower', wider.min() >= -2e-3, f'by {-wider.min():.3g}')
            searched(f'tolerance envelope over {backing}: highest reflection', bounds[5],
                     highest_inside(f, [0.], resonant, (.05, .04, .03), backing)[0, 0])
            truth[5] = bounds[5]
            box = np.array(list(itertools.product(np.linspace(-1, 1, 21), repeat=3)))
            t, e, m = (1 + box * [.05, .04, .03]).T[:, :, None]
            every = np.repeat(np.array(f)[None], len(box), 0)
            gamma = fields(every.ravel(), 0., 'te', [(eps * np.broadcast_to(e, every.shape).ravel(),
                           mu * np.broadcast_to(m, every.shape).ravel(), d * np.broadcast_to(t, every.shape).ravel())
                           for eps, mu, d in resonant], backing)[0].reshape(every.shape)
            z = ETA0 * (1 + gamma) / (1 - gamma)
            most = np.array([z.real.min(0), z.real.max(0), z.imag.min(0), z.imag.max(0)])
            over = (bounds[:4] - most) * np.array([-1, 1, -1, 1])[:, None] / size[:4]
            p.check(f'tolerance envelope over {backing}: not beyond the tolerances', over.max() <= .02,
                    f'by {over.max():.3g}')
        else:
            close(f'tolerance envelope over {backing}', bounds / abs(truth).max(1)[:, None],
                  truth / abs(truth).max(1)[:, None], 2e-3)
    p.text('tolerance envelope: note', got['note'])

with p.step('coating check'):
    coat, angles = STACKS['magnetic slab'] + [(2.2 - .02j, 1, .0015)], (20., 40., 60.)
    report = assess_scalar_coating(BAND, layers(coat), angles, include_details=True)
    z = ETA0 * (1 + fields(BAND, 0., 'te', coat)[0]) / (1 - fields(BAND, 0., 'te', coat)[0])
    for pol in POLS:
        got = np.array(report['error_grids'][pol.upper()])
        p.value(f'coating check: reflection error of one impedance, {pol} [f, angle]', got)
        wave = [ETA0 * np.cos(np.radians(a)) ** (-1 if pol == 'te' else 1) for a in angles]
        close(f'coating check: reflection error of one impedance, {pol}', got,
              np.array([abs((z - w) / (z + w) - fields(BAND, a, pol, coat)[0]) for a, w in zip(angles, wave)]).T)
    p.text('coating check: report', coating_report_text(report))

# --- material files ---------------------------------------------------------------
from ibc.io import (load_project_file, read_material_table, save_project_file, write_impedance_bundle,
                    write_material_table)
from ibc.table_conversion import ColumnMapping, TableOptions, export_table

ROWS = np.array([(8, 4, -.5, 1.2, -.1), (10, 3.9, -.6, 1.1, -.2), (12, 3.7, -.7, 1.05, -.25)])
HEADER = 'frequency_hz,eps_real,eps_imag,mu_real,mu_imag'


def save_text(name, *lines, encoding='utf-8'):
    path = p.work / name
    path.write_text('\n'.join(lines) + '\n', encoding=encoding)
    return path


def joined(rows, mark=','):
    return [mark.join(f'{v:.12g}' for v in row) for row in rows]


def columns(table):
    eps, mu = np.array(table.eps_r), np.array(table.mu_r)
    return np.column_stack([table.freq_ghz, eps.real, eps.imag, mu.real, mu.imag])


with p.step('material files'):
    for unit, scale in (('Hz', 1e9), ('kHz', 1e6), ('MHz', 1e3), ('GHz', 1)):
        path = save_text(f'{unit}.csv', HEADER.replace('hz', unit), *joined(ROWS * [scale, 1, 1, 1, 1]))
        close(f'material file in {unit}', columns(read_material_table(path)), ROWS, 1e-12)
    path = save_text('messy.csv', '# measured in a waveguide', '', 'mu_imag, Mu_Real, eps_r_imag, eps_r_real, Freq [GHz]',
                     '# second run', *joined(ROWS[::-1, ::-1]), encoding='utf-8-sig')
    close('material file with comments, other column order and falling frequency', columns(read_material_table(path)),
          ROWS, 1e-12)
    write_material_table(p.work / 'copy.csv', read_material_table(path))
    p.check('material file written and read back', np.array_equal(columns(read_material_table(p.work / 'copy.csv')),
                                                                 columns(read_material_table(path))))
    p.text('material file: header', read_csv(p.work / 'copy.csv')[1])
    good = joined(ROWS * [1e9, 1, 1, 1, 1])
    for name, lines in {
            'gain written as positive loss': [HEADER, '8e9,4,.5,1,0'],
            'a repeated frequency': [HEADER, *good, good[0]],
            'millihertz': [HEADER.replace('hz', 'mHz'), *good],
            'a missing column': [HEADER.rsplit(',', 1)[0], '8e9,4,-.5,1'],
            'an extra column': [HEADER, good[0] + ',7'],
            'text in a number column': [HEADER, '8e9,four,-.5,1,0'],
            'a value that is not finite': [HEADER, '8e9,nan,-.5,1,0'],
            'a file without data': [HEADER]}.items():
        path = save_text('bad.csv', *lines)
        refused(name, lambda: read_material_table(path))
    for name, terms in DEBYE.items():
        table = read_material_table(p.tree / 'tools/FREDDY/materials' / f'demo_{name}.csv')
        close(f'demo material {name}', [table.freq_ghz, table.eps_r, table.mu_r],
              [DEMO_F, *(debye(term, DEMO_F) for term in terms)], 1e-7)
    rows = [(8., 200., -50.), (9., 210., 30.)]
    write_impedance_bundle(p.work / 'air.csv', rows, backing='air')
    p.text('free-standing impedance file: note and header', ' '.join(read_csv(p.work / 'air.csv')[0])
           + ' ' + read_csv(p.work / 'air.csv')[1])
    refused('an impedance file with negative resistance', lambda: write_impedance_bundle(
        p.work / 'air.csv', [(8., -20., 0.)]))

with p.step('file converter without its dialog'):
    source = save_text('field.txt', '! probe scan', 'x_in;tilt_deg;load_kohm;delay_ns;f_mhz', '1.5;90;.377;2.5;1.0D4',
                       '3;-45;.05;1;9.5D3')
    table = [('x', 'in', 'mm', 25.4), ('tilt', 'deg', 'rad', np.pi / 180), ('load', 'kohm', 'ohm', 1e3),
             ('delay', 'ns', 's', 1e-9), ('f', 'MHz', 'GHz', 1e-3)]
    export_table(source, p.work / 'field.csv', TableOptions(), [
        ColumnMapping(name, i, '', old, new) for i, (name, old, new, _) in enumerate(table)]
        + [ColumnMapping('polarization', None, '7')])
    _, header, data = read_csv(p.work / 'field.csv')
    p.text('converted table: header', header)
    p.value('converted table', data)
    factors = [factor for *_, factor in table] + [1]
    close('converted table', data / factors, [[1.5, 90, .377, 2.5, 1e4, 7], [3, -45, .05, 1, 9.5e3, 7]], 1e-10)
    known = {'Hz': dict(kHz=1e3, MHz=1e6, GHz=1e9, THz=1e12), 'rad': dict(deg=np.pi / 180), 'ohm': dict(kohm=1e3),
             's': dict(ms=1e-3, us=1e-6, ns=1e-9), 'm': {'cm': .01, 'mm': .001, 'in': .0254, 'ft': .3048}}
    units = [(unit, base, factor) for base, row in known.items() for unit, factor in row.items()]
    export_table(source, p.work / 'units.csv', TableOptions(), [ColumnMapping(f'c{i}', None, '3', unit, base)
                                                                for i, (unit, base, _) in enumerate(units)])
    close('conversion factor of every unit', read_csv(p.work / 'units.csv')[2] / [factor for *_, factor in units], 3, 1e-12)
    refused('a conversion from length to angle', lambda: export_table(source, p.work / 'x.csv', TableOptions(), [
        ColumnMapping('x', 0, '', 'in', 'deg')]))
    refused('writing over the source table', lambda: export_table(source, source, TableOptions(), [ColumnMapping('x', 0)]))
    short = save_text('short.txt', 'a,b', '1,2', '3')
    refused('a table with a short row', lambda: export_table(short, p.work / 'x.csv', TableOptions(), [
        ColumnMapping('a', 0)]))

with p.step('project folder can move'):
    here, there = p.work / 'project', p.work / 'moved'
    here.mkdir()
    write_material_table(here / 'skin.csv', read_material_table(p.work / 'copy.csv'))
    save_project_file(here / 'wing.json', dict(layers=[dict(file_0deg=str(here / 'skin.csv'))],
                                               controls=dict(output=str(here / 'z.csv'))))
    here.rename(there)
    state = load_project_file(there / 'wing.json')
    p.check('a moved project finds its files', state['layers'][0]['file_0deg'] == str(there / 'skin.csv')
            and state['controls']['output'] == str(there / 'z.csv'), state)

# --- the pages inside GRIM --------------------------------------------------------
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QDialogButtonBox, QLineEdit, QPushButton


def open_page(name):
    gui.nav_group.button(gui._mode_labels.index(name)).click()
    p.pump()


def enter(setting, value):
    """Type a value into the field that shows a setting, so the link between the two is used as well."""
    setting.set('7.0625')
    field = next((w for w in gui.findChildren(QLineEdit) if w.text() == '7.0625'), None)
    if field is None:
        raise LookupError(f'no field for the setting that should become {value}')
    field.setText(str(value))


def press(button):
    """Click a button and wait for the background task it starts."""
    if not button.isEnabled():
        raise RuntimeError(f'button "{button.text()}" is disabled')
    button.click()
    p.pump(lambda: not gui.job_is_running(), what=button.text())


def write(mode, setting, button, path):
    """Compute a page and write its file. Up to UPD-177 Compute wrote it under the name on the page."""
    if hasattr(gui, 'tolerance_workspace'):
        enter(setting, path)
        press(button)
        return
    before = sorted(p.work.rglob('*'))
    press(button)
    p.check(f'{mode} computes without writing a file', sorted(p.work.rglob('*')) == before)
    action = gui.analysis_panels[mode].csv_action
    p.check(f'{mode} can be exported', action.isEnabled())
    p.files.append(path)
    action.trigger()
    p.pump(lambda: not gui.job_is_running(), what=f'the export of {mode}')


def named(kind, text, parent=None):
    """The button or menu entry with this wording."""
    return next(w for w in (parent or gui).findChildren(kind) if w.text() == text)


def ok(dialog):
    dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()


def set_range(dialog, span):
    dialog.range_controls.toggle.setChecked(span is not None)
    for field, value in zip(dialog.range_controls.fields, span or ()):
        field.setText(str(value))


def layer_answer(inches, span, preset='', eps=0):
    """Fill the layer dialog from a preset material or a constant permittivity, and accept it."""
    def fill(dialog):
        dialog.thickness_var.set(inches)
        if preset:
            dialog.preset_combo.setCurrentText(preset)
            named(QPushButton, 'Use', dialog).click()
        else:
            dialog.source_combo.setCurrentIndex(1)
            for var, value in zip(dialog.constant_vars.values(), (eps.real, eps.imag, 1, 0)):
                var.set(value)
        set_range(dialog, span)
        ok(dialog)
    return fill


def sheet_answer(ohms, span):
    def fill(dialog):
        dialog.rs_var.set(ohms)
        set_range(dialog, span)
        ok(dialog)
    return fill


# Names of curves since UPD-178, and the ones that this probe has always recorded them under.
RENAMED = {'ε′': "eps'", 'ε″': "eps''", 'μ′': "mu'", 'μ″': "mu''", 'Best stack': 'Best complete stack',
           'Worst stack': 'Worst complete stack'}


def curves(figure):
    """Labeled curves of a figure as {label: [x, y]}."""
    return {RENAMED.get(line.get_label(), line.get_label()): np.array(line.get_data(), float)
            for ax in figure.axes for line in ax.lines if not line.get_label().startswith('_')}


def color_map(ax):
    """Cell centers and values of the map in one set of axes."""
    mesh = next(c for c in ax.collections if hasattr(c, 'get_coordinates'))
    corner = mesh.get_coordinates()
    x, y = corner[0, :, 0], corner[:, 0, 1]
    return (x[1:] + x[:-1]) / 2, (y[1:] + y[:-1]) / 2, np.array(mesh.get_array()).reshape(len(y) - 1, len(x) - 1)


def wording(figure):
    return ' || '.join(f'{ax.get_title()} | {ax.get_xlabel()} | {ax.get_ylabel()}' for ax in figure.axes)


def numbers(table, columns):
    return [[float(table.item(row, c).text()) for c in columns] for row in range(table.rowCount())]


def passing(f, level, limit):
    """Widest passing band in GHz, passing share in % and worst level of a curve drawn between its samples."""
    fine = np.linspace(f[0], f[-1], 200001)
    good = np.interp(fine, f, level) <= limit
    edges = np.flatnonzero(np.diff(np.concatenate([[0], good, [0]])))
    return [max(edges[1::2] - edges[::2], default=0) * (fine[1] - fine[0]), 100 * good.mean(), max(level)]


def skin(f, first=.18, last=.12, ohms=250.):
    """The stack built on the page, in the form fields() takes."""
    return [(*demo('low_loss', f), first * INCH), (ohms,), (5 - 1.2j, 1, last * INCH)]


SKIN = [layer_answer(.18, (.165, .195, .015), 'Demo: Low-loss dielectric'), sheet_answer(250, (200, 300, 100)),
        layer_answer(.12, (.11, .13, .01), eps=5 - 1.2j)]
F = np.array(STUDY_F)
with p.step('FREDDY opens inside GRIM'):
    window = p.window()
    tabs, home = window.main_tabs, window.freddy_integration
    tabs.setCurrentIndex([tabs.tabText(i) for i in range(tabs.count())].index('FREDDY'))
    p.pump()
    gui = home.workspace
    p.check('FREDDY loads inside GRIM', gui is not None, home.load_error)
    p.text('FREDDY pages', ' | '.join(gui._mode_labels))
    p.check('nothing can be attached to GHOST yet', not home.attach_to_ghost_button.isEnabled())

with p.step('build a stack on the page'):
    # Built in the wrong order with one layer too many, then put right with the buttons.
    for button, answer in ((gui.layer_add_btn, SKIN[2]), (gui.layer_add_btn, SKIN[0]), (gui.layer_add_sheet_btn, SKIN[1]),
                           (gui.layer_add_btn, layer_answer(1, None, eps=2 + 0j))):
        p.on_dialog['LayerDialog'] = p.on_dialog['SheetDialog'] = answer
        button.click()
    gui.layer_remove_btn.click()                       # nothing is selected yet, so this only warns
    p.check('removing without a selection changes nothing', len(gui.layers) == 4)
    gui.layer_list.setCurrentRow(3)
    gui.layer_remove_btn.click()
    gui.layer_list.setCurrentRow(0)
    gui.layer_down_btn.click()
    gui.layer_down_btn.click()
    p.on_dialog['LayerDialog'] = layer_answer(-1, None, 'Demo: Low-loss dielectric')
    gui.layer_add_btn.click()
    p.check('a layer of negative thickness is not added', len(gui.layers) == 3)
    rows = [gui.layer_list.item(i).text() for i in range(gui.layer_list.count())]
    p.text('layer list', '\n'.join(rows))
    first, middle, last = gui.layers
    p.value('stack on the page', [first.thickness_in, middle.sheet_resistance, last.thickness_in])
    close('stack on the page', [first.thickness_in, first.inv_t_min_in, first.inv_t_max_in, first.inv_t_accuracy_in,
                                middle.sheet_resistance, middle.inv_rs_min, middle.inv_rs_max, middle.inv_rs_accuracy,
                                last.thickness_in, last.constant_eps_real, last.constant_eps_imag, last.constant_mu_real,
                                last.constant_mu_imag], [.18, .165, .195, .015, 250, 200, 300, 100, .12, 5, -1.2, 1, 0])
    p.check('the preset points to its file', first.file_0deg.endswith('demo_low_loss.csv'), first.file_0deg)

with p.step('impedance page'):
    open_page('Impedance')
    for setting, value in ((gui.f_start_var, 8), (gui.f_stop_var, 13), (gui.f_step_var, .625)):
        enter(setting, value)
    gui.uncertainty_var.set(True)
    for setting, value in ((gui.unc_t_pct_var, 5), (gui.unc_eps_pct_var, 4), (gui.unc_mu_pct_var, 0)):
        enter(setting, value)
    write('Impedance', gui.output_var, gui.compute_btn, p.work / 'coating.csv')
    p.text('impedance page: status', gui.status_label.text())
    impedance_file('impedance page', p.work / 'coating.csv', skin, F)
    panel = gui.analysis_panels['Impedance']
    truth = fields(F, 0., 'te', skin(F))[0]
    z = ETA0 * (1 + truth) / (1 - truth)
    views = {}
    for view in ('Resistance', 'Reactance', 'Frequency curves', 'Tolerance envelope', 'Power balance'):
        panel.view.setCurrentText(view)
        views[view] = curves(panel.figure)
        p.text(f'impedance page, {view}: axes', wording(panel.figure))
        for label, (x, y) in views[view].items():
            near = abs(x[:, None] - F).argmin(0)       # the plot may hold more frequencies than asked for
            views[view][label] = y[near]
            p.value(f'impedance page, {view}: {label}', y[near])
    close('impedance page: resistance', views['Resistance']['Nominal stack selected'], z.real)
    close('impedance page: reactance', views['Reactance']['Nominal stack selected'], z.imag)
    close('impedance page: reflection', views['Frequency curves']['Nominal stack selected'], db(truth))
    power = views['Power balance']
    close('impedance page: power balance', [power['Reflected'], power['Absorbed'], power['Transmitted']],
          [100 * abs(truth)**2, 100 - 100 * abs(truth)**2, 0 * F])
    ladder = np.linspace(-1, 1, 201)
    cases = [(1 + .05 * a, 1 + .04 * b) for a, b in [*itertools.product((-1, 1), repeat=2), *((x, 0) for x in ladder),
                                                      *((0, x) for x in ladder)]]
    worst = over_pec(F, [0.], [grown(skin(F), t, e) for t, e in cases])[:, 0, 0].max(0)
    if SEARCHED:
        searched('impedance page: worst reflection within tolerances', views['Tolerance envelope'][
            'Worst analyzed reflection'], highest_inside(F, [0.], skin(F), (.05, .04, 0))[0, 0])
    else:
        close('impedance page: worst reflection within tolerances', views['Tolerance envelope'][
            'Worst analyzed reflection'], worst, 2e-2)
    panel.view.setCurrentText('Frequency curves')
    p.value('impedance page: band, coverage, worst, null, margin', numbers(panel.table, (2, 3, 4, 5, 7)))
    p.text('impedance page: note', (getattr(panel, 'note', None) or panel.notice).text())
    p.text('impedance page: run summary', panel.result.summary)
    p.text('uncertainty file: columns', read_csv(p.work / 'coating_uncertainty.csv')[1])
    p.check('the impedance can be attached to GHOST', home.attach_to_ghost_button.isEnabled())
    gui.backing_combo.setCurrentText('air')
    write('Impedance', gui.output_var, gui.compute_btn, p.work / 'open.csv')
    panel.view.setCurrentText('Resistance')
    air = fields(F, 0., 'te', skin(F), 'air')[0]
    x, y = curves(panel.figure)['Nominal stack selected']
    close('impedance page: resistance free-standing', y[abs(x[:, None] - F).argmin(0)], (ETA0 * (1 + air) / (1 - air)).real,
          1e-7)
    p.text('free-standing impedance file: header', read_csv(p.work / 'open.csv')[1])

with p.step('coating check on the page'):
    refused_before = len(p.dialogs)
    press(gui.coating_check_btn)                       # still free-standing, which cannot coat a conductor
    p.check('a free-standing stack is refused as a coating', len(p.dialogs) == refused_before + 1 and panel.coating is None)
    gui.backing_combo.setCurrentText('pec')
    press(gui.coating_check_btn)
    p.text('coating check on the page: axes', wording(panel.figure))
    for pol, (x, y) in curves(panel.figure).items():
        p.value(f'coating check on the page: {pol} error against angle', [x, y])
        waves = [ETA0 * np.cos(np.radians(a)) ** (-1 if pol == 'TE' else 1) for a in x]
        close(f'coating check on the page: {pol} error', y, [max(abs((z - w) / (z + w) - fields(F, a, pol.lower(), skin(F))[0]))
                                                              for a, w in zip(x, waves)])

with p.step('batch page'):
    open_page('IBC Batch')
    gui.ibc_batch_layer_combo.setCurrentIndex(1)       # the constant layer; sheets are not offered
    gui.ibc_batch_unit_combo.setCurrentText('mm')
    named(QPushButton, 'Use current layer range').click()
    p.text('batch page: range copied from the layer, mm', ' '.join(v.get() for v in (
        gui.ibc_batch_start_var, gui.ibc_batch_stop_var, gui.ibc_batch_step_var)))
    (p.work / 'batch').mkdir()
    enter(gui.ibc_batch_output_dir_var, p.work / 'batch')
    enter(gui.ibc_batch_prefix_var, 'skin')
    p.text('batch page: plan', gui.ibc_batch_preview_label.text())
    press(gui.ibc_batch_export_btn)
    files = sorted((p.work / 'batch').glob('*.csv'))
    p.text('batch page: files', ' '.join(f.name for f in files))
    for name, t in zip(files, (.11, .12, .13)):
        impedance_file(f'batch page file {name.name}', name, lambda f: skin(f, last=t), F)
    p.check('several files clear the file to attach', not home.attach_to_ghost_button.isEnabled())
    panel = gui.analysis_panels['IBC Batch']
    truth = np.array([db(fields(F, 0., 'te', skin(F, last=t))[0]) for t in (.11, .12, .13)])
    panel.view.setCurrentText('Heatmap')
    x, y, image = color_map(panel.figure.axes[0])
    near = abs(y[:, None] - F).argmin(0)
    p.value('batch page: map', image[near])
    close('batch page: map', image[near], truth.T)
    close('batch page: map axes', [*x, *y[near]], [*(25.4 * np.array([.11, .12, .13])), *F], 1e-6)
    p.text('batch page: map wording', wording(panel.figure))
    p.value('batch page: band, coverage, worst, null, margin', numbers(panel.table, (2, 3, 4, 5, 7)))
    panel.selected_picker.setCurrentIndex(2)
    press(panel.use_ibc)
    p.check('the chosen file can be attached to GHOST', home._attachable_path == files[2].resolve(), home._attachable_path)

METRICS = {'metal_loss_db': 'pec_reflection_db', 'metal_phase_deg': 'pec_reflection_phase_deg',
           'metal_absorption_db': 'pec_absorbed_power_db', 'air_loss_db': 'air_reflection_db',
           'air_phase_deg': 'air_reflection_phase_deg', 'air_absorption_db': 'air_absorbed_power_db',
           'insertion_loss_db': 'transmission_db', 'insertion_phase_deg': 'transmission_phase_deg'}
WIDE, TILTS = np.arange(4, 16.1, 1.5), np.arange(0, 61, 20.)
with p.step('off-angle page'):
    open_page('Off Angle')
    for setting, value in ((gui.angle_f_start_var, 4), (gui.angle_f_stop_var, 16), (gui.angle_f_step_var, 1.5),
                           (gui.angle_start_var, 0), (gui.angle_stop_var, 60), (gui.angle_step_var, 20),
                           (gui.angle_unc_t_pct_var, 5),
                           (gui.angle_unc_eps_pct_var, 0), (gui.angle_unc_mu_pct_var, 0)):
        enter(setting, value)
    gui.wave_pol_var.set('Both')
    gui.angle_uncertainty_var.set(True)
    write('Off Angle', gui.angle_output_var, gui.angle_compute_btn, p.work / 'tilt.csv')
    panel = gui.analysis_panels['Off Angle']
    pec = {pol: np.array([fields(WIDE, a, pol, skin(WIDE))[0] for a in TILTS]).T for pol in POLS}
    # Only thickness is uncertain, so its bounds are the extremes of nine steps between -5 and +5 %.
    spread = over_pec(WIDE, TILTS, [grown(skin(WIDE), t) for t in 1 + np.linspace(-.05, .05, 9)]).transpose(1, 0, 3, 2)
    # From UPD-221 on the upper bound is searched between them.
    upper = highest_inside(WIDE, TILTS, skin(WIDE), (.05, 0, 0)).transpose(0, 2, 1) if SEARCHED else spread.max(1)
    for pol in POLS:
        path = p.work / f'tilt_{pol.upper()}.csv'
        _, header, data = read_csv(path)
        p.text(f'off-angle file, {pol}: header', header)
        column = dict(zip(header.split(','), data.T))
        air, through = np.array([fields(WIDE, a, pol, skin(WIDE), 'air') for a in TILTS]).transpose(1, 2, 0)
        close(f'off-angle file, {pol}: frequency and angle', np.stack([column['frequency_hz'] / 1e9, column['angle_deg']]),
              np.stack([np.repeat(WIDE, len(TILTS)), np.tile(TILTS, len(WIDE))]))
        got = {key: column[name].reshape(len(WIDE), -1) for key, name in METRICS.items()}
        for key, values in got.items():
            p.value(f'off-angle file, {pol}: {key} [f, angle]', values)
        close(f'off-angle file, {pol}: reflection over PEC', phasor(got['metal_loss_db'], got['metal_phase_deg']), pec[pol])
        close(f'off-angle file, {pol}: reflection free-standing', phasor(got['air_loss_db'], got['air_phase_deg']), air)
        close(f'off-angle file, {pol}: transmission', phasor(got['insertion_loss_db'], got['insertion_phase_deg']), through)
        close(f'off-angle file, {pol}: absorbed power', 10 ** (np.array([got['metal_absorption_db'],
                                                                          got['air_absorption_db']]) / 10),
              [1 - abs(pec[pol])**2, 1 - abs(air)**2 - abs(through)**2])
        every = spread[POLS.index(pol)]                # [step, f, angle]
        most = upper[POLS.index(pol)]
        close(f'off-angle file, {pol}: lower bound', column['pec_reflection_db_min'], every.min(0).ravel())
        searched(f'off-angle file, {pol}: upper bound', column['pec_reflection_db_max'], most.ravel())
        if pol == 'tm':
            panel.polarization.setCurrentText('TM')
        panel.view.setCurrentText('Heatmap')
        for bound, truth in enumerate((db(pec[pol]), most, every.min(0), most - every.min(0))):
            panel.bound.setCurrentIndex(bound)
            x, y, image = color_map(panel.figure.axes[0])
            shown = panel.bound.currentText()
            p.text(f'off-angle page, {pol}: map of {shown}', wording(panel.figure))
            (searched if bound in (1, 3) else close)(f'off-angle page, {pol}: map of {shown}', image, truth)
            close(f'off-angle page, {pol}: map axes of {shown}', [*x, *y], [*TILTS, *WIDE], 1e-9)
        panel.bound.setCurrentIndex(0)
        p.value(f'off-angle page, {pol}: band, coverage, worst, null, margin', numbers(panel.table, (2, 3, 4, 5, 7)))
        truth = [passing(WIDE, db(pec[pol][:, i]), -10) for i in range(len(TILTS))]
        close(f'off-angle page, {pol}: band, coverage and worst level', numbers(panel.table, (2, 3, 4)), truth, 6e-3)
    p.text('off-angle page: run summary', panel.result.summary)
    widest = max(passing(WIDE, db(row), -10)[0] for row in pec['te'].T)
    quoted = float(re.search(r'([\d.]+) GHz @', panel.result.summary)[1])
    p.value('off-angle page: widest band quoted in the run summary, GHz', quoted)
    p.value('off-angle page: that band agrees with the drawn curve', abs(quoted - widest) < .01)
    metric = getattr(panel, 'quantity', panel.metric)    # its name up to UPD-086
    metric.setCurrentText('Transmission (dB)')
    panel.view.setCurrentText('At selected frequency')
    panel.frequency.setValue(8.6)                      # the nearest computed frequency is 8.5 GHz
    x, y = panel.figure.axes[0].lines[0].get_data()
    p.value('off-angle page: transmission across angle at 8.5 GHz, TM', y)
    close('off-angle page: transmission across angle at 8.5 GHz, TM', y, db(through[3]))
    p.text('off-angle page: slice wording', wording(panel.figure) + ' ' + panel.selection_readout.text())
    metric.setCurrentText('PEC reflection (dB)')
    panel.target.setValue(-15)
    panel.start.setValue(7)
    panel.stop.setValue(12.25)
    for view, column in (('Bandwidth', 0), ('Band coverage', 1)):
        panel.view.setCurrentText(view)
        drawn = curves(panel.figure)
        inside = np.array([7, *WIDE[(WIDE > 7) & (WIDE < 12.25)], 12.25])
        for label, levels in (('Nominal', db(pec['tm'])), ('Worst analyzed reflection', most)):
            p.value(f'off-angle page, {view}: {label}', drawn[label][1])
            close(f'off-angle page, {view}: {label}', drawn[label][1],
                  [passing(inside, np.interp(inside, WIDE, row), -15)[column] for row in levels.T],
                  5e-3 + SEARCHED * (label != 'Nominal') * (.02, .5)[column])
        p.text(f'off-angle page, {view}: axes', wording(panel.figure))
    panel.view.setCurrentText('TE/TM comparison')
    maps = [color_map(ax)[2] for ax in panel.figure.axes[:2]]
    close('off-angle page: TE and TM side by side', maps, [db(pec['te']), db(pec['tm'])])
    p.text('off-angle page: TE and TM side by side', wording(panel.figure))
    p.files.append(p.work / 'comparison.csv')
    panel.export_action.trigger()
    p.pump(lambda: not gui.job_is_running(), what='the comparison export')
    rows = [row for pol in ('TE', 'TM') for row in csv.DictReader(
        (p.work / f'comparison_{pol}.csv').read_text(encoding='utf-8-sig').splitlines())]
    p.value('comparison file: angle, band, coverage, worst, margin, null', [[float(row[k]) for k in (
        'selection_value', 'widest_band_ghz', 'coverage_pct', 'worst_reflection_db', 'margin_db',
        'sampled_null_full_sweep_ghz')] for row in rows])
    p.text('comparison file: columns', ','.join(rows[0]))
    p.text('comparison file: stack', rows[0]['stack_at_run'])

FIRST, LAST = (.165, .18, .195), (.11, .12, .13)
with p.step('thickness page'):
    open_page('Thickness')
    study = getattr(gui, 'thickness_tab', None) or gui.tolerance_workspace
    for key, value in dict(f_start=8, f_stop=13, f_step=.625, a_start=0, a_stop=40, a_step=40, target=-14).items():
        study.fields[key].setText(str(value))
    study.fields['polarization'].setCurrentText('Both')
    p.text('thickness page: workload', study.workload.text())
    press(study.run_button)
    p.text('thickness page: progress', study.progress_label.text())
    joint = over_pec(F, STUDY_A, [skin(F, a, b) for a in FIRST for b in LAST]).reshape(3, 3, 2, 2, 9)
    truth = {0: joint[:, 1], 1: joint[1], 2: joint.reshape(9, 2, 2, 9)}    # [case, pol, angle, f] of each study
    peaks = {row: cases.max((1, 2, 3)) for row, cases in truth.items()}
    p.value('thickness page: best peak, worst peak, worst margin', numbers(study.summary, (1, 2, 3)))
    close('thickness page: best peak, worst peak, worst margin', numbers(study.summary, (1, 2, 3)),
          [[v.min(), v.max(), -14 - v.max()] for v in peaks.values()], 1e-4)
    p.text('thickness page: passing cases', ', '.join(study.summary.item(row, 4).text() for row in range(3)))
    p.check('thickness page: passing cases', [study.summary.item(row, 4).text() for row in range(3)] ==
            [f'{(v <= -14).sum()} / {len(v)}' for v in peaks.values()])
    p.text('thickness page: best and worst stacks', study.stack_details.text() if hasattr(study, 'stack_details') else
           '\n'.join(' | '.join(study.summary.item(row, c).text() for c in (0, 5, 6)) for row in range(3)))
    study.angle_choice.setCurrentIndex(2)              # 40 degrees; the first entry pools all angles
    study.pol_choice.setCurrentIndex(1)
    for index in range(3):
        (study.parameter_choice if hasattr(study, 'parameter_choice') else study.panel_choice).setCurrentIndex(index + 1)
        ax = study.figure.axes[0]
        x, low, high = np.array([(x, *np.sort(v[v[:, 0] == x, 1])[[0, -1]]) for v in [
            ax.collections[0].get_paths()[0].vertices] for x in np.unique(v[:, 0])]).T
        p.value(f'thickness page, study {index + 1}: envelope at 40 deg, TM', [low, high])
        close(f'thickness page, study {index + 1}: envelope at 40 deg, TM', [x, low, high],
              [F, truth[index][:, 1, 1].min(0), truth[index][:, 1, 1].max(0)])
        p.text(f'thickness page, study {index + 1}: axes', wording(study.figure))
    study.view.setCurrentText('Whole-band best/worst stacks')
    drawn = curves(study.figure)
    order = peaks[2].argsort(kind='stable')
    close('thickness page: best and worst complete stack at 40 deg, TM',
          [drawn['Best complete stack'][1], drawn['Worst complete stack'][1]], truth[2][[order[0], order[-1]], 1, 1])
    study.view.setCurrentText('Layer sensitivity')
    lost = [bar.get_width() for bar in study.figure.axes[0].patches]
    p.value('thickness page: margin lost by each layer', lost)
    close('thickness page: margin lost by each layer', lost,
          np.sort([peaks[row].max() - joint[1, 1].max() for row in (0, 1)]))
    p.text('thickness page: sensitivity axes', wording(study.figure))
    study.detail_layer.setCurrentIndex(1)
    study.detail_angle.setCurrentIndex(1)
    panel = study.detail_panel
    panel.view.setCurrentText('Heatmap')
    x, y, image = color_map(panel.figure.axes[0])
    p.value('thickness page: last layer at 40 deg, TE', image)
    close('thickness page: last layer at 40 deg, TE', image, truth[1][:, 0, 1].T)
    close('thickness page: map axes', [*x, *y], [*LAST, *F])
    p.files.append(p.work / 'envelopes.csv')
    study.export_csv()
    p.pump(lambda: not gui.job_is_running(), what='the envelope export')
    p.text('thickness page: exported files', ' '.join(sorted(f.name for f in p.work.glob('envelopes*.csv'))))

with p.step('inverse design page'):
    open_page('Inverse Design')
    for setting, value in ((gui.inv_target_start_var, 8), (gui.inv_target_stop_var, 12.5), (gui.inv_target_step_var, 1.5),
                           (gui.inv_angle_start_var, 0), (gui.inv_angle_stop_var, 40), (gui.inv_angle_step_var, 40),
                           (gui.inv_unc_t_pct_var, 6), (gui.inv_unc_eps_pct_var, 4), (gui.inv_unc_mu_pct_var, 0),
                           (gui.inv_top_n_var, 4), (gui.inv_requirement_db_var, -12.5)):
        enter(setting, value)
    gui.inv_wave_pol_var.set('Both')
    gui.inv_score_mode_var.set(INVERSE_SCORE_MODE_OPTIONS[2])
    press(gui.inv_check_btn)
    p.text('inverse page: setup check', gui.inv_setup_status.text())
    press(gui.inv_run_btn)
    band = np.array(SEARCH_F)
    options = [(a, ohms, b) for a in FIRST for ohms in (200., 300.) for b in LAST]
    every = over_pec(band, SEARCH_A, [grown(skin(band, a, b, ohms), t, e) for a, ohms, b in options
                                      for t, e in sorted(scales)]).reshape(len(options), len(scales), 2, 2, 4)
    gaps = every.max((1, 2, 3, 4)) + 12.5
    # Worst case of each design by polarization, angle and frequency: of the fixed cases, or anywhere in the tolerances.
    inside = np.array([highest_inside(band, SEARCH_A, skin(band, a, b, ohms), (.06, .04, 0)) for a, ohms, b in options]
                      ) if SEARCHED else every.max(1)
    peak = inside.max((1, 2, 3)) + 12.5
    best = peak.argsort(kind='stable')[:4]
    curve = inside.max((1, 2))[best]                   # worst case of each kept design against frequency
    table = gui.inv_results_list
    p.text('inverse page: columns', ' | '.join(table.horizontalHeaderItem(c).text() for c in range(table.columnCount())))
    got = np.array(numbers(table, (2, 3, 4, 5, 6, 7, 8)))
    p.value('inverse page: gap, coverage, band, deepest, worst, thickness, margin', got)
    truth = np.array([[peak[i], *(passing(band, row, -12.5)[k] for k in (1, 0)), row.min(), row.max(),
                       options[i][0] + options[i][2], -peak[i]] for i, row in zip(best, curve)])
    allowed = np.array([.02, .5, .03, .02, .02, 0, .02]) * SEARCHED + 6e-3
    close('inverse page: gap, coverage, band, deepest, worst, thickness, margin', (got - truth) / allowed, 0, 1)
    p.text('inverse page: status', gui.inv_result_status.text())
    if hasattr(gui, 'inv_requirement_status'):         # up to UPD-177
        p.text('inverse page: requirement', gui.inv_requirement_status.text())
    p.text('inverse page: selected design', gui.inv_selected_description.text())
    drawn = curves(gui.inv_figure)
    p.value('inverse page: curves of the kept designs', [drawn[k][1] for k in sorted(drawn) if k.startswith('#')])
    searched('inverse page: curves of the kept designs', [drawn[k][1] for k in sorted(drawn) if k.startswith('#')], curve)
    for view in range(1, 5):
        gui.inv_plot_view.setCurrentIndex(view)
        p.text(f'inverse page, {gui.inv_plot_view.currentText()}: axes', wording(gui.inv_figure))
        ax = gui.inv_figure.axes[0]
        if view == 1:
            close('inverse page: depth against bandwidth', ax.collections[0].get_offsets(), truth[:, [2, 3]],
                  .03 if SEARCHED else 1e-4)
        elif view == 2:
            close('inverse page: history', ax.collections[0].get_offsets()[:, 1], gaps)
        elif view == 3:
            x, y, image = color_map(ax)
            searched('inverse page: angle map of the best design', image, inside[best[0]].max(0).T)
            close('inverse page: angle map axes', [*x, *y], [*SEARCH_A, *band])
        else:
            gui.inv_inspect_angle.setCurrentIndex(1)
            drawn = curves(gui.inv_figure)
            searched('inverse page: tolerance envelope at 40 deg',
                     [drawn['Nominal'][1], drawn['Worst analyzed reflection'][1]],
                     [every[best[0]][sorted(scales).index((1, 1)), :, 1].max(0), inside[best[0]][:, 1].max(0)])
    gui.inv_plot_view.setCurrentIndex(0)

with p.step('verify and apply a design'):
    named(QPushButton, 'Verify candidates…').click()
    checker = gui._inverse_verification_dialog
    p.pump()
    for key, value in dict(samples=16, seed=5, levels=1).items():
        checker.fields[key].setText(str(value))
    press(checker.run_button)
    p.pump(lambda: checker.export_button.isEnabled(), what='the verification to finish')
    p.value('verification dialog: candidate, margin, change', numbers(checker.table, (0, 1, 2)))
    p.text('verification dialog: worst condition', checker.details.text())
    for row in range(checker.table.rowCount()):
        report = checker.result['candidates'][row]
        worst, choice = report['worst_condition'], options[best[row]]
        f = np.array([worst['frequency_ghz']])
        close(f'verification dialog: margin of design {row + 1}', report['worst_margin_db'], -12.5 - over_pec(
            f, [worst['angle_deg']], [grown(skin(f, choice[0], choice[2], choice[1]), *worst['deviations_or_scales'])])[
                0, POLS.index(worst['polarization']), 0, 0], 1e-9)
    checker.reject()
    table.setCurrentRow(1)
    asked = len(p.dialogs)
    press(gui.inv_apply_btn)
    a, ohms, b = options[best[1]]
    close('applying the second design changes the stack', [gui.layers[0].thickness_in, gui.layers[1].sheet_resistance,
                                                           gui.layers[2].thickness_in], [a, ohms, b], 1e-12)
    p.text('applied design', '\n'.join(p.dialogs[asked:]) or gui.status_label.text())

def component_answer(preset, amount, density):
    def fill(dialog):
        dialog.preset_combo.setCurrentText(preset)
        named(QPushButton, 'Use', dialog).click()
        dialog.parts_var.set(amount)
        dialog.density_var.set(density)
        ok(dialog)
    return fill


MIX_F = np.arange(8, 12.1, .5)
with p.step('material mix page'):
    open_page('Material Mix')
    for answer in (component_answer('Demo: Low-loss dielectric', 63, 1.1),
                   component_answer('Demo: Lossy dielectric', 37, 2.4)):
        p.on_dialog['MixComponentDialog'] = answer
        gui.mix_add_btn.click()
    for setting, value in ((gui.mix_target_start_var, 8), (gui.mix_target_stop_var, 12), (gui.mix_target_step_var, .5),
                           (gui.mix_thickness_var, .12)):
        enter(setting, value)
    gui.mix_rule_var.set(fc.MIX_RULE_LABELS['bruggeman'])
    press(gui.mix_preview_btn)
    low, lossy = (demo(name, MIX_F)[0] for name in ('low_loss', 'lossy_dielectric'))
    eps = mixed('bruggeman', low, lossy, .37)
    drawn = curves(gui.fig)
    p.value('mix page: eps and mu', [drawn[k][1] for k in ("eps'", "eps''", "mu'", "mu''")])
    close('mix page: eps and mu', [drawn[k][1] for k in ("eps'", "eps''", "mu'", "mu''")],
          [eps.real, eps.imag, eps * 0 + 1, eps * 0])
    close('mix page: loss tangent', drawn['tan δε'][1], -eps.imag / eps.real)
    p.text('mix page: axes', wording(gui.fig))
    # The bars compare every rule at the middle of the band.
    bars = [bar.get_height() for bar in gui.ax_angle_slice.patches]
    names = [label.get_text() for label in gui.ax_angle_slice.get_xticklabels()]
    p.value('mix page: eps and mu of every rule at 10 GHz', bars)
    p.text('mix page: rules compared', ' | '.join(names))
    keys = [next(key for key, label in fc.MIX_RULE_LABELS.items() if label.startswith(name)) for name in names]
    p.check('mix page: every rule is compared', sorted(keys) == sorted(RULES), keys)
    close('mix page: eps of every rule at 10 GHz', bars[:len(keys)],
          [mixed(rule, low[4], lossy[4], .37).real for rule in keys])
    p.text('mix page: summary', gui.mix_summary_label.text())
    p.files.append(p.work / 'mix.csv')
    press(gui.mix_export_btn)
    data = read_csv(p.work / 'mix.csv')[2]
    close('mixed material file', data, np.column_stack([MIX_F * 1e9, eps.real, eps.imag, eps * 0 + 1, eps * 0]).real, 1e-6)
    p.check('the mixed material can be attached to GHOST', home._attachable_kind == 'material')

with p.step('recipe for a target material'):
    # Ask for the material just exported: the search has to find 37 % again.
    gui.mix_objective_var.set(MIX_OBJECTIVE_OPTIONS[1])
    gui.mix_prop_source_var.set(MIX_PROP_SOURCE_OPTIONS[1])
    enter(gui.mix_prop_file_var, p.work / 'mix.csv')
    for setting, value in ((gui.mix_max_evals_var, 40), (gui.mix_top_n_var, 3), (gui.mix_seed_var, 11)):
        enter(setting, value)
    press(gui.mix_run_btn)
    p.value('mix page: best recipe, vol %, and mismatch, %', [100 * gui.mix_candidates[0].fractions[1],
                                                               gui.mix_candidates[0].score_db])
    close('mix page: best recipe', gui.mix_candidates[0].fractions, [.63, .37], 1e-4)
    p.text('mix page: recipes', '\n'.join(gui.mix_results_list.item(i).text() for i in range(gui.mix_results_list.count())))
    p.text('mix page, target properties: axes', wording(gui.fig))

with p.step('recipe for a target absorption'):
    gui.mix_objective_var.set(MIX_OBJECTIVE_OPTIONS[2])
    gui.mix_perf_metric_var.set('PEC-backed absorption (%)')
    gui.mix_perf_wave_pol_var.set('TM')
    for setting, value in ((gui.mix_perf_target_var, 70), (gui.mix_perf_angle_start_var, 0),
                           (gui.mix_perf_angle_stop_var, 40), (gui.mix_perf_angle_step_var, 20)):
        enter(setting, value)
    gui.mix_refine_var.set(False)
    press(gui.mix_run_btn)
    share = gui.mix_candidates[0].fractions[1]
    x, y, image = color_map(gui.ax_heatmap)
    slab = [(mixed('bruggeman', low, lossy, share), 1, .12 * INCH)]
    truth = np.array([100 * (1 - abs(fields(MIX_F, a, 'tm', slab)[0])**2) for a in (0., 20., 40.)]).T
    p.value('mix page, absorption: best share', share)
    p.value('mix page, absorption: map', image)
    close('mix page, absorption: map', image, truth)
    close('mix page, absorption: map axes', [*x, *y], [0, 20, 40, *MIX_F])
    close('mix page, absorption: worst shortfall', gui.mix_candidates[0].worst_mean_db, 70 - truth.min())
    drawn = curves(gui.fig)
    close('mix page, absorption: worst over angle and over frequency',
          [*drawn['worst angle'][1], *drawn['worst frequency'][1]], [*truth.min(1), *truth.min(0)])
    p.text('mix page, absorption: axes', wording(gui.fig))
    p.files.append(p.work / 'mix layer.csv')
    before = len(gui.layers)
    press(gui.mix_apply_btn)
    p.check('the mix becomes a layer', len(gui.layers) == before + 1 and gui.layers[-1].file_0deg.endswith('mix layer.csv')
            and abs(gui.layers[-1].thickness_in - .12) < 1e-12)
    p.text('mix page: messages', '\n'.join(p.dialogs[-3:]))

with p.step('material explorer page'):
    open_page('Material Explorer')
    explorer = gui.material_explorer
    explorer.add_stack_button.click()
    explorer.add_mix_button.click()
    magnetic = p.tree / 'tools/FREDDY/materials/demo_magnetic_loss.csv'
    p.files.append([magnetic])
    explorer.add_files_button.click()
    p.text('explorer: materials', ' | '.join(explorer.source_list.item(i).text() for i in range(explorer.source_list.count())))
    explorer.compare_frequency_edit.setText('9.3')
    explorer.compare_button.click()
    model = explorer.frequency_model
    shown = [[model.index(row, col).data() for col in range(model.columnCount())] for row in range(model.rowCount())]
    p.text('explorer: comparison at 9.3 GHz', '\n'.join(' | '.join(map(str, row)) for row in shown))
    p.text('explorer: comparison columns', ' | '.join(str(model.headerData(c, Qt.Horizontal)) for c in range(model.columnCount())))
    p.text('explorer: status', explorer.status_label.text() + ' ' + explorer.compare_status_label.text())
    model = explorer.summary_model
    p.text('explorer: summary', '\n'.join(' | '.join(str(model.index(row, col).data()) for col in range(model.columnCount()))
                                           for row in range(model.rowCount())))
    row = next(row for row in shown if row[0] == 'demo_magnetic_loss.csv')
    eps, mu = demo('magnetic_loss', 9.3)
    p.value('explorer: magnetic demo at 9.3 GHz', [float(v) for v in row[2:8]])
    close('explorer: magnetic demo at 9.3 GHz', [float(v) for v in row[2:8]],
          [eps.real, eps.imag, mu.real, mu.imag, -eps.imag / eps.real, -mu.imag / mu.real], 1e-6)
    p.text('explorer: axes', wording(explorer.figure))
    for ax, (which, part) in zip(explorer.axes, itertools.product((0, 1), (np.real, np.imag))):
        line = next(line for line in ax.lines if line.get_label() == 'demo_magnetic_loss.csv')
        x, y = np.array(line.get_data(), float)
        p.value(f'explorer: {ax.get_title()} of the magnetic demo', y[::20])
        close(f'explorer: {ax.get_title()} of the magnetic demo', y, part(demo('magnetic_loss', x)[which]), 1e-6)

def choose(dialog, row, source, old='As written', new='As written', name=None):
    """Point one row of the column table at a source column (index) or a constant (text), with its units."""
    table = dialog.mapping
    if name:
        table.item(row, 0).setText(name)
    table.item(row, 0).setCheckState(Qt.CheckState.Checked)
    combo = table.cellWidget(row, 1)
    combo.setCurrentIndex(combo.findData(None if isinstance(source, str) else source))
    if isinstance(source, str):
        table.cellWidget(row, 2).setText(source)
    table.cellWidget(row, 3).setCurrentText(old)
    table.cellWidget(row, 4).setCurrentText(new)


with p.step('file converter window'):
    # A bridge readout with its own column names becomes a material file that FREDDY can open.
    save_text('bridge.txt', 'Lab 4, waveguide cell', "f_MHz;er;ei;sample", '8000;4;-.5;a', '10000;3.9;-.6;a', '12000;3.7;-.7;a')

    def convert(dialog):
        dialog.path_edit.setText(str(p.work / 'bridge.txt'))
        dialog.skip_rows.setValue(1)
        dialog.refresh_button.click()
        p.text('converter window: columns found', ' | '.join(dialog.names))
        choose(dialog, 0, 0, 'MHz', 'Hz', name='frequency')
        choose(dialog, 1, 1, name='eps_real')
        choose(dialog, 2, 2, name='eps_imag')
        choose(dialog, 3, '1', name='mu_real')
        dialog.add_button.click()
        choose(dialog, 4, '0', name='mu_imag')
        dialog.preview_conversion_button.click()
        p.text('converter window: preview', ' | '.join(dialog.preview.horizontalHeaderItem(c).text() for c in range(5)) + ' | '
               + ' '.join(dialog.preview.item(2, c).text() for c in range(5)))
        p.files.append(p.work / 'cell.csv')
        dialog.submit_button.click()
        p.pump(lambda: dialog.job is None, what='the conversion')
        p.text('converter window: status', dialog.status.text())
        return 0

    p.on_dialog['FileConverterDialog'] = convert
    gui.file_converter_action.trigger()
    p.text('converted material file: header', read_csv(p.work / 'cell.csv')[1])
    close('converted material file opens as a material', columns(read_material_table(p.work / 'cell.csv')),
          [[8, 4, -.5, 1, 0], [10, 3.9, -.6, 1, 0], [12, 3.7, -.7, 1, 0]], 1e-12)

with p.step('project saved and reopened'):
    open_page('Impedance')
    gui.output_var.set(str(p.work / 'too far.csv'))
    press(gui.compute_btn)                             # the mixed layer has no data above 12 GHz
    p.check('a sweep past the data writes no file', not (p.work / 'too far.csv').exists())
    p.text('message for a sweep past the data', p.dialogs[-1])
    enter(gui.f_stop_var, 12)
    enter(gui.f_step_var, .5)
    gui.uncertainty_var.set(False)
    write('Impedance', gui.output_var, gui.compute_btn, p.work / 'before.csv')
    p.files.append(p.work / 'skin.json')
    named(QAction, 'Save Project…').trigger()
    p.check('a saved project is clean', not gui.is_dirty())
    state = json.loads((p.work / 'skin.json').read_text(encoding='utf-8'))['state']
    p.text('project file: contents', ' '.join(sorted(state)) + ' / ' + ' '.join(sorted(state['controls'])))
    p.text('project file: layers', re.sub(r'"[^"]*/', '"', json.dumps(state['layers'], indent=1)))
    kept, recipe = [replace(layer) for layer in gui.layers], [dict(part) for part in gui.mix_components]
    # Left out: the theme, three settings no page shows anymore, and a relative path that returns as an absolute one.
    settings = {name: var for name, var in vars(gui).items() if name.endswith('_var') and name not in (
        'dark_mode_var', 'inv_max_evals_var', 'inv_refine_var', 'inv_seed_var', 'thk_output_var', 'status_var')}
    before = {name: var.get() for name, var in settings.items()}
    gui.layer_list.setCurrentRow(3)
    gui.layer_remove_btn.click()
    gui.mix_list.setCurrentRow(0)
    gui.mix_remove_btn.click()
    study.fields['target'].setText('-20')
    for name, value in before.items():
        if isinstance(value, bool):
            settings[name].set(not value)
        elif re.fullmatch(r'-?[\d.]+', value):
            settings[name].set('1.5')
    for var, value in ((gui.wave_pol_var, 'TE'), (gui.inv_wave_pol_var, 'TM'), (gui.backing_var, 'air'),
                       (gui.ibc_batch_unit_var, 'in'), (gui.mix_rule_var, fc.MIX_RULE_LABELS['log']),
                       (gui.mix_objective_var, MIX_OBJECTIVE_OPTIONS[0]), (gui.mix_perf_wave_pol_var, 'TE'),
                       (gui.inv_score_mode_var, INVERSE_SCORE_MODE_OPTIONS[0])):
        var.set(value)
    p.check('a changed project is not clean', gui.is_dirty())
    p.files.append(p.work / 'skin.json')
    named(QAction, 'Load Project…').trigger()
    p.check('reopening restores the layers', gui.layers == kept, gui.layers)
    p.check('reopening restores the recipe', gui.mix_components == recipe, gui.mix_components)
    lost = [name for name, var in settings.items() if var.get() != before[name]]
    p.check('reopening restores every setting', not lost and study.fields['target'].text() == '-14', lost)
    write('Impedance', gui.output_var, gui.compute_btn, p.work / 'after.csv')
    p.check('the reopened project gives the same file', (p.work / 'after.csv').read_bytes() ==
            (p.work / 'before.csv').read_bytes())
    f = MIX_F
    impedance_file('reopened project', p.work / 'after.csv', lambda f: skin(f, a, b, ohms) + [(
        np.interp(f, MIX_F, mixed('bruggeman', low, lossy, share)), 1, .12 * INCH)], f)

with p.step('hand-off to GHOST'):
    # A strip of two segments is enough to receive a surface impedance.
    save_text('strip.geo', 'Title: strip', '', 'Segment: top 2', 'properties: 2 -20 0 0 0', '-1 0 0 0', '0 0 1 0', '',
              'IBCS_Resistances:', '', 'Dielectrics:', '')
    home.attach_to_ghost_button.click()
    p.text('attaching without a geometry', p.dialogs[-1])
    ghost = window.ghost_integration
    geometry = ghost.workspace.geometry_tab
    p.files.append(p.work / 'strip.geo')
    geometry.btn_load.click()
    (p.work / 'exports').mkdir()
    write('Impedance', gui.output_var, gui.compute_btn, p.work / 'exports' / 'coat.csv')
    home.attach_to_ghost_button.click()
    p.text('attaching to a geometry', p.dialogs[-1])
    p.text('GHOST impedance table', ' '.join(geometry.table_ibc.item(0, c).text() for c in range(2)))
    p.check('GHOST gets an exact copy beside its geometry', (p.work / 'coat.csv').read_bytes() ==
            (p.work / 'exports' / 'coat.csv').read_bytes())

with p.step('table import into GRIM'):
    # Field of six point targets, written with names and units GRIM cannot recognize by itself.
    az, tilt, f = np.arange(-10, 10.1, 2), [2.5], np.arange(9, 10.1, .25)
    exact = point_targets(az, tilt, f)
    lines = ['f_meas_MHz;table_rad;chan;lin;ph_rad;level']
    for (i, a), (j, freq), (k, pol) in itertools.product(enumerate(az), enumerate(f), enumerate(('VV', 'HH'))):
        e = exact[i, 0, j, k]
        lines.append(f'{freq * 1e3:.10g};{np.radians(a):.15g};{pol};{abs(e):.15g};{np.angle(e):.15g};{db(e):.15g}')
    save_text('range.txt', *lines)

    def label(phase, magnitude, representation):
        def fill(dialog):
            p.text(f'table import, {representation}: rows to label', ' | '.join(
                dialog.mapping.item(row, 0).text() for row in range(dialog.mapping.rowCount())))
            dialog.submit_button.click()
            p.text(f'table import, {representation}: message before labeling', dialog.status.text())
            for row, source, *units in ((0, 0, 'MHz', 'GHz'), (1, 1, 'rad', 'deg'), (2, '2.5', 'deg', 'deg'), (3, 2),
                                        (4, magnitude)):
                choose(dialog, row, source, *units)
            if phase is None:
                dialog.mapping.item(5, 0).setCheckState(Qt.CheckState.Unchecked)
            else:
                choose(dialog, 5, phase, 'rad', 'deg')
            dialog.magnitude_format.setCurrentText(representation)
            dialog.submit_button.click()
            p.pump(lambda: dialog.dataset is not None, what='the labeled import')
            return 1
        return fill

    for phase, magnitude, representation in ((4, 3, 'RCS amplitude (sqrt(m²))'), (None, 5, 'RCS (dBsm)')):
        p.on_dialog['TableImportDialog'] = label(phase, magnitude, representation)
        rows = window.table.rowCount()
        window._handle_files_dropped([str(p.work / 'range.txt')])
        p.pump(lambda: window.table.rowCount() > rows and not window._background_job_active(), what='the imported table')
        grid = window.table.item(rows, 0).data(Qt.ItemDataRole.UserRole)
        name = f'table import, {representation}'
        p.value(f'{name}: axes', [*grid.azimuths, *grid.elevations, *grid.frequencies])
        close(f'{name}: axes', [*grid.azimuths, *grid.elevations, *grid.frequencies], [*az, 2.5, *f], 1e-6)
        order = [list(grid.polarizations).index(pol) for pol in ('VV', 'HH')]
        power = np.array(grid.rcs_power)[..., order]
        p.value(f'{name}: power', power)
        close(f'{name}: power', power / (abs(exact)**2).max(), abs(exact)**2 / (abs(exact)**2).max(), 1e-6)
        if phase is not None:
            close(f'{name}: complex field', np.array(grid.rcs)[..., order], exact, 1e-5)
        p.text(f'{name}: status', window.status.currentMessage())
        p.text(f'{name}: units', json.dumps(grid.units, sort_keys=True))

with p.step('magnitude representations'):
    # One sample of 4 (m2, m or a ratio) at 10 GHz, written every way the import dialog offers.
    from GRIM_Backend.io.mapped_table import MAGNITUDE_FORMATS, grid_from_mapped_rows
    level = 10 * np.log10(4)
    written = {'RCS power (m²)': 4, 'RCS amplitude (sqrt(m²))': 2, 'RCS (dBsm)': level, 'Scattering width (m)': 4,
               'Scattering width (dBke)': level + 10 * np.log10(2 * np.pi * 10e9 / 299792458), 'Power ratio': 4,
               'Amplitude ratio': 2, 'Power ratio (dB)': level}
    p.text('table import: magnitude representations offered', ' | '.join(MAGNITUDE_FORMATS))
    for name, value in written.items():
        grid = grid_from_mapped_rows([(1, dict(frequency=10, azimuth=0, elevation=0, polarization='VV', magnitude=value))],
                                     'point.csv', name)
        close(f'table import, power stored from {name}', grid.rcs_power, 4, 1e-6)
        p.text(f'table import, quantity stored from {name}', f"{grid.units['rcs_linear_quantity']}, {grid.units['rcs_log_unit']}")

with p.step('close'):
    window.close()
    p.pump()
    p.check('the window closes', not window.isVisible())

p.finish()
