"""GHOST's exact fields of round bodies against a calculation of my own, from Maxwell's equations with 60 digits and more.

    PYTHONPATH=CHECKOUT/tools/GHOST python other_series.py [CASES] [SEED]

Cylinders: metal, impedance or solid cores under up to three layers, seen from the source and from the side. Spheres: solid, coated metal, several layers.
The media are drawn at random, among them strong absorbers. For each kind: how many differ by more than 1e-9 of the amplitude, and the largest error in dB.
"""
import sys
import warnings

import mpmath as mp
import numpy as np

from ghost_backend.validation import cylinder, sphere

warnings.simplefilter('ignore')
np.seterr(all='ignore')
C0, ETA0 = 299792458.0, 376.730313668
cases, seed = int(sys.argv[1]) if len(sys.argv) > 1 else 24, int(sys.argv[2]) if len(sys.argv) > 2 else 1
rng = np.random.default_rng(seed)
F = 10e9
K0 = 2 * np.pi * F / C0


def table(k, r, half, highest):
    """J and H2 of the orders half - 1 to half + highest at k*r: H2 upwards from two values, J downwards and scaled by one."""
    z, half = k * r, mp.mpf(half)
    h = [mp.hankel2(half - 1, z), mp.hankel2(half, z)]
    for n in range(highest):
        h.append(2 * (half + n) / z * h[-1] - h[-2])
    first = highest + int(abs(z)) + 4 * mp.mp.dps                # there J is smaller than the last digit
    j = [mp.mpf(0), mp.mpf(10) ** -mp.mp.dps]
    for n in range(first, -1, -1):
        j.append(2 * (half + n) / z * j[-1] - j[-2])
    j.reverse()                                                  # j[0] has the order half - 1, as h[0] has
    place = 0 if abs(j[0]) > abs(j[1]) else 1
    scale = mp.besselj(half - 1 + place, z) / j[place]
    return [scale * x for x in j[:highest + 2]], h


def wave(tables, n, k, r, half):
    """J and H2 (cylinder) or their products with sqrt(r) (sphere, half = 1/2) at r, with their slopes over r."""
    nu, out = n + mp.mpf(half), []
    for values in tables:
        u, slope = values[n + 1], k * values[n] - nu / r * values[n + 1]
        if half:
            u, slope = mp.sqrt(r) * u, mp.sqrt(r) * (slope + u / (2 * r))
        out += [u, slope]
    return out


def coefficients(core, layers, tm, orders, half=0, k0=K0):
    """Outgoing over incident in air for each order. The field u and w*u' are continuous.

    Cylinder: TM has u = Ez, w = 1/mu, TE has u = Hz, w = 1/eps. Sphere (Debye): TM has w = 1/eps, TE has w = 1/mu.
    """
    swap = tm if half else not tm                  # which of the two materials is in w
    k0 = mp.mpf(float(k0))
    media = [(k0 * mp.sqrt(mp.mpc(e) * mp.mpc(m)), 1 / mp.mpc(e if swap else m)) for _, e, m in layers]
    media.append((k0, mp.mpf(1)))
    radii = [mp.mpf(core[0])] + [mp.mpf(layer[0]) for layer in layers]
    orders = [int(n) for n in orders]
    if len(core) == 3:
        k, w = k0 * mp.sqrt(mp.mpc(core[1]) * mp.mpc(core[2])), 1 / mp.mpc(core[1] if swap else core[2])
        solid = (k, w, table(k, radii[0], half, max(orders)))
    at = [(table(k, inner, half, max(orders)), table(k, outer, half, max(orders))) for (k, _), inner, outer in zip(media, radii, radii[1:])]
    air = table(k0, radii[-1], half, max(orders))
    found = []
    for n in orders:
        if len(core) == 3:                          # solid: regular at the center
            k, w, tables = solid
            u, f, _, _ = wave(tables, n, k, radii[0], half)
            f = w * f
        elif len(core) == 2 and core[1] != 0:       # exp(+jwt), current n x H: Ez = Zs*Hphi with Hphi = Ez'/(jwu) and Zs*Hz = Hz'/(jwe)
            zs = mp.mpc(core[1]) / mp.mpf(ETA0)
            u, f = (mp.mpf(1), 1j * k0 / zs) if tm else (mp.mpf(1), 1j * k0 * zs)
        elif half:                                  # metal sphere: TM u' = 0, TE u = 0
            u, f = (mp.mpf(1), mp.mpf(0)) if tm else (mp.mpf(0), mp.mpf(1))
        else:                                       # metal cylinder: TM u = 0, TE u' = 0
            u, f = (mp.mpf(0), mp.mpf(1)) if tm else (mp.mpf(1), mp.mpf(0))
        for (k, w), (low, high), inner, outer in zip(media, at, radii, radii[1:]):
            j, dj, h, dh = wave(low, n, k, inner, half)
            size = w * (j * dh - h * dj)            # two equations for a wave of a*J + b*H2
            a, b = (u * w * dh - f * h) / size, (f * j - u * w * dj) / size
            j, dj, h, dh = wave(high, n, k, outer, half)
            u, f = a * j + b * h, w * (a * dj + b * dh)
        j, dj, h, dh = wave(air, n, k0, radii[-1], half)
        found.append((u * dj - f * j) / (f * h - u * dh))
    return found


def digits(core, layers):
    """60 digits more than the waves grow or fade on their way."""
    loss = sum(abs(np.sqrt(complex(e) * complex(m)).imag) * r for r, e, m in list(layers) + ([core] if len(core) == 3 else []))
    return 60 + int(2 * K0 * loss / np.log(10))


def highest(core, layers):
    x = max([K0 * r * max(1, abs(np.sqrt(complex(e) * complex(m)))) for r, e, m in list(layers) + ([core] if len(core) == 3 else [])] + [K0 * max([core[0]] + [layer[0] for layer in layers])])
    x = min(x, 3 * K0 * max([core[0]] + [layer[0] for layer in layers]) + 10)          # air holds no more than k0*r waves
    return int(K0 * max([core[0]] + [layer[0] for layer in layers]) + 5 * x ** (1 / 3) + 12)


def material():
    kind = rng.integers(5)
    if kind == 0:
        return complex(rng.uniform(1, 12)), complex(rng.uniform(1, 3))                             # no loss
    if kind == 1:
        return complex(rng.uniform(2, 6), -rng.uniform(.001, .1)), 1 + 0j                          # little loss
    if kind == 2:
        return complex(rng.uniform(2, 15), -rng.uniform(1, 10)), complex(rng.uniform(1, 3), -rng.uniform(.2, 3))   # absorber
    if kind == 3:
        return complex(rng.uniform(10, 40), -rng.uniform(5, 30)), 1 + 0j                           # carbon
    return complex(-rng.uniform(1, 8), -rng.uniform(.1, 1)), complex(rng.uniform(1, 2), -rng.uniform(0, .5))       # below its resonance


def of_ghost(formula, *arguments):
    """What GHOST's formula gives; not a number when it stops with an error."""
    try:
        return formula(*arguments)
    except (ArithmeticError, ValueError, np.linalg.LinAlgError):
        return np.nan


def compare(name, mine, theirs, box):
    wrong = float(abs(theirs - mine) / abs(mine)) if np.isfinite(theirs) else np.inf
    decibel = abs(20 * np.log10(abs(theirs) / abs(mine))) if np.isfinite(theirs) and theirs != 0 else np.inf
    box.setdefault(name, []).append((wrong, decibel))


box = {}
for number in range(cases):
    size = 10 ** rng.uniform(-2.5, -.85)                                   # 3 mm to 0.14 m, up to 9 wavelengths across
    layers, r = [], size
    for _ in range(rng.integers(1, 4)):
        r += 10 ** rng.uniform(-3.5, -1.8)
        layers.append((r, *material()))
    kind = ('metal', 'impedance', 'solid')[number % 3]
    core = {'metal': (size,), 'impedance': (size, complex(rng.uniform(5, 500), rng.uniform(-200, 200))), 'solid': (size, *material())}[kind]
    turn = (0., float(rng.uniform(0, 180)))[number % 2]
    mp.mp.dps = digits(core, layers)
    n = np.arange(highest(core, layers))
    for pol in ('TM', 'TE'):
        a = coefficients(core, layers, pol == 'TM', n)
        mine = complex(-4j * mp.fsum(c * (-1) ** int(k) * (2 if k else 1) * mp.cos(int(k) * mp.radians(turn)) for k, c in zip(n, a)))
        if hasattr(cylinder, 'layered_cylinder_amplitude'):
            compare(f'cylinder, {kind} core, 1 to 3 layers', mine, of_ghost(cylinder.layered_cylinder_amplitude, core, layers, F, pol, turn), box)
        if len(layers) == 1 and not turn:
            wide, e, m = layers[0]
            old = (of_ghost(cylinder.sigma_coated_pec_cylinder, size, wide, e, m, F, pol) if kind == 'metal' else
                   of_ghost(cylinder.sigma_coated_impedance_cylinder, size, wide, e, m, core[1], F, pol) if kind == 'impedance' else
                   of_ghost(cylinder.sigma_two_layer_dielectric_cylinder, size, wide, e, m, core[1], core[2], F, pol))
            compare(f'cylinder, {kind} core, one layer: width', abs(mine) ** 2 / (4 * K0), old, box)
    # spheres
    mine = []
    solid = (size, *material())
    for body in ((solid, []), ((size,), layers)):
        mp.mp.dps = digits(*body)
        n = np.arange(1, highest(*body))
        tm, te = (coefficients(*body, way, n, .5) for way in (True, False))
        mine.append(float((2 * np.pi / K0) ** 2 / (4 * np.pi) * abs(mp.fsum((-1) ** int(k) * (2 * int(k) + 1) * (x - y) for k, x, y in zip(n, tm, te))) ** 2))
        if not body[1]:
            weight = 2 * n + 1
            total = [float(2 * np.pi / K0 ** 2 * mp.fsum(int(w) * (abs(x) ** 2 + abs(y) ** 2) for w, x, y in zip(weight, tm, te))),
                     float(-2 * np.pi / K0 ** 2 * mp.fsum(int(w) * mp.re(x + y) for w, x, y in zip(weight, tm, te)))]
    compare('sphere, solid', mine[0], of_ghost(sphere.sigma_dielectric_sphere, *solid, F), box)
    for name, a, b in zip(('scattered', 'taken out'), total, sphere.cross_sections_dielectric_sphere(*solid, F)):
        compare(f'sphere, solid: power {name}', a, b, box)
    compare('sphere, metal under 1 to 3 layers', mine[1], of_ghost(sphere.sigma_multilayer_pec_sphere, [size] + [layer[0] for layer in layers], [layer[1] for layer in layers], [layer[2] for layer in layers], F), box)
    if len(layers) == 1:
        compare('sphere, metal under one layer', mine[1], of_ghost(sphere.sigma_coated_pec_sphere, size, *layers[0], F), box)
bad = 0
for name, all_of in sorted(box.items()):
    off = sum(not w < 1e-9 for w, _ in all_of); bad += off
    none = sum(not np.isfinite(w) for w, _ in all_of)
    far = [(w, d) for w, d in all_of if np.isfinite(w) and np.isfinite(d)] or [(np.inf, np.inf)]
    print(f'{name:48} {len(all_of):3} values, {off:3} off by more than 1e-9; largest error {max(w for w, _ in far):.1e}, {max(d for _, d in far):.2g} dB' + (f'; {none} without a value' if none else ''))
print('ALL RIGHT' if not bad else f'{bad} WRONG')
