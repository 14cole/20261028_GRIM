"""ring_gap.py WIDE DEEP [FILL="1;3-0.05j;8-0.5j,1.5-0.8j"] [GHZ=10,5] [RADIUS=.2] [LOOKS=0,20,40,60,75,85] [MODES=8,16] [COAT=0.04,8-0.5j,1.5-0.8j]

A ring-shaped gap in a flat metal skin, exact and without GRIM.

A gap WIDE inches wide and DEEP inches deep around a head of RADIUS inches, empty or full of a material (eps or eps,mu), in an endless flat metal skin.
The field in its mouth is a sum of the modes of the gap (a short coaxial line, closed at the bottom), all orders around the axis. Below the
mouth each mode has its own admittance; above it the mouth radiates into the half space, worked out over all plane waves. No part is taken as thin. COAT = thickness in inches, eps,
mu: a coating that goes on over the gap; the gap then begins at the metal below it.
Looks in degrees from the axis; levels in dBsm.
"""
import sys
import numpy as np
from numpy.polynomial.legendre import leggauss, legvander, legder, legval
from scipy.linalg import eigh
from scipy.special import jv
C0, MU = 299792458., 4e-7 * np.pi
ETA = MU * C0


def modes_of(a, b, m, count, nodes=None, degree=None):
    """The gap's modes of order m: (kind, cutoff) and the two field parts at the nodes, orthonormal over rho d rho."""
    degree = degree or 2 * count + 16; nodes = nodes or 2 * degree + 80
    x, g = leggauss(nodes); half = (b - a) / 2; rho = (a + b) / 2 + half * x; w = half * g
    V = legvander(x, degree); D = np.array([legval(x, legder(row)) for row in np.eye(degree + 1)]).T / half
    out = []
    def solve(T):
        P, Q = V @ T, D @ T
        stiff = (Q * (w * rho)[:, None]).T @ Q + (P * (w * m * m / rho)[:, None]).T @ P; mass = (P * (w * rho)[:, None]).T @ P
        value, vec = eigh(stiff, mass); return np.sqrt(np.maximum(value, 0)), P @ vec, Q @ vec
    if m == 0: out.append(('TEM', 0., 1 / rho / np.sqrt(np.log(b / a)), 0 * rho))
    cut, P, Q = solve(np.eye(degree + 1))                                                                  # closed walls: the slope is zero there
    for i in range(count + 1):
        if m == 0: continue                                                                                # without a field across the gap: not needed for thin gaps, left out for order 0
        out.append(('TE', cut[i], -m / rho * P[:, i] / cut[i], Q[:, i] / cut[i]))
    T = np.zeros((degree + 1, degree - 1))                                                                 # zero at both walls
    for i in range(degree - 1): T[i, i], T[i + 2, i] = 1, -1
    cut, P, Q = solve(T)
    for i in range(count): out.append(('TM', cut[i], Q[:, i] / cut[i], -m / rho * P[:, i] / cut[i]))
    return rho, w, [o[0] for o in out], np.array([o[1] for o in out]), np.array([o[2] for o in out]), np.array([o[3] for o in out])


def spectra(rho, w, er, ef, m, kappa):
    """The part of each mode along and across the direction of a plane wave of wave number kappa: two arrays (mode, kappa)."""
    U, W = np.empty((len(er), len(kappa))), np.empty((len(er), len(kappa)))
    for start in range(0, len(kappa), 4000):
        s = slice(start, start + 4000); z = np.outer(rho, kappa[s]); low, high = jv(m - 1, z), jv(m + 1, z)
        slope, ratio = (low - high) / 2, (low + high) / 2                                                   # J_m' and m J_m / z
        r = (w * rho)[None, :]
        U[:, s] = (er * r) @ slope - (ef * r) @ ratio; W[:, s] = -(er * r) @ ratio + (ef * r) @ slope
    return U, W


def under_coat(coat, k, kappa, tm, te):
    """Admittances seen from the metal through a coating for the two kinds of plane waves, and how much of a wave from outside reaches the metal."""
    thick, eps, mu = coat[0] * .0254, complex(coat[1]), complex(coat[2]); om = k * C0
    z = np.sqrt(k * k * eps * mu - kappa ** 2 + 0j); z = np.where((z.imag > 0) | ((z.imag == 0) & (z.real < 0)), -z, z); out = []
    for own, outside in ((om * eps / (C0 ** 2 * MU) / z, tm), (z / (om * MU * mu), te)):
        back = (own - outside) / (own + outside) * np.exp(-2j * z * thick)
        out.append((own * (1 - back) / (1 + back), 2 * np.exp(-1j * z * thick) / (1 + np.exp(-2j * z * thick) + outside / own * (1 - np.exp(-2j * z * thick)))))
    return out


def levels(wide, deep, fills, ghz, looks, radius=.2, count=8, reach=6., orders=None, coat=None):
    a, d = radius * .0254, deep * .0254; b = a + wide * .0254; k = 2 * np.pi * ghz * 1e9 / C0; om = k * C0
    looks = np.radians(np.asarray(looks, float)); orders = orders if orders is not None else int(np.ceil(k * b)) + 5
    x, g = leggauss(10)
    def panels(edges, f, df):
        lo, hi = edges[:-1, None], edges[1:, None]; t = ((lo + hi) / 2 + (hi - lo) / 2 * x).ravel(); return f(t), ((hi - lo) / 2 * g).ravel() * df(t)
    first = panels(np.linspace(0, np.pi / 2, 9), lambda t: k * np.sin(t), lambda t: k * np.cos(t))
    second = panels(np.linspace(0, np.arccosh(4.), 9), lambda t: k * np.cosh(t), lambda t: k * np.sinh(t))
    top = reach * (count + 1) * np.pi / (b - a); step = np.pi / b
    third = panels(np.linspace(4 * k, top, int((top - 4 * k) / step) + 2), lambda t: t, lambda t: 1 + 0 * t)
    kappa = np.concatenate([first[0], second[0], third[0]]); dk = np.concatenate([first[1], second[1], third[1]])
    kz = np.where(kappa < k, 1, -1j) * np.sqrt(np.abs(k * k - kappa ** 2)); tm, te = om / (C0 ** 2 * MU) / kz, kz / (om * MU)
    through = 1., 1.
    if coat:
        (tm, _), (te, _) = under_coat(coat, k, kappa, tm, te)
        flat = k * np.sin(looks); up = k * np.cos(looks); through = [part[1] for part in under_coat(coat, k, flat, om / (C0 ** 2 * MU) / up, up / (om * MU))]
    total = [{'VV': 0j, 'HH': 0j} for _ in fills]
    for m in range(orders + 1):
        rho, w, kinds, cut, er, ef = modes_of(a, b, m, count)
        U, W = spectra(rho, w, er, ef, m, kappa); outer = (U * (tm * kappa * dk)) @ U.T + (W * (te * kappa * dk)) @ W.T
        u, v = spectra(rho, w, er, ef, m, k * np.sin(looks))
        for i, fill in enumerate(fills):
            eps, mu = fill if isinstance(fill, tuple) else (fill, 1.)
            z = np.sqrt(k * k * complex(eps) * complex(mu) - cut ** 2 + 0j); z = np.where((z.imag > 0) | ((z.imag == 0) & (z.real < 0)), -z, z)
            own = np.where(np.array(kinds) == 'TE', z / (om * MU * complex(mu)), om * complex(eps) / (C0 ** 2 * MU) / z); t = np.exp(-2j * z * d)
            both = np.linalg.solve(outer + np.diag(own * (1 + t) / (1 - t)), np.eye(len(er)))
            scale = 1j * om * MU / ETA ** 2 * 4 / (2 if m == 0 else 1) * (-1) ** (m - 1)
            total[i]['VV'] = total[i]['VV'] + scale * through[0] ** 2 * np.einsum('pa,pq,qa->a', u, both, u)
            total[i]['HH'] = total[i]['HH'] + scale * through[1] ** 2 * np.cos(looks) ** 2 * np.einsum('pa,pq,qa->a', v, both, v)
    return [{pol: 20 * np.log10(np.abs(f) + 1e-30) + 10 * np.log10(4 * np.pi) for pol, f in t.items()} for t in total]


if __name__ == '__main__':
    opt = dict(s.split('=', 1) for s in sys.argv[3:] if '=' in s); looks = [float(v) for v in opt.get('LOOKS', '0,20,40,60,75,85').split(',')]
    fills = [tuple(complex(p) for p in v.split(',')) if ',' in v else complex(v) for v in opt.get('FILL', '1;3-0.05j').split(';')]
    print('looks from the axis                      ' + ''.join('%7.0f' % v for v in looks))
    for ghz in map(float, opt.get('GHZ', '10,5').split(',')):
        for count in map(int, opt.get('MODES', '8').split(',')):
            for name, out in zip(opt.get('FILL', '1;3-0.05j').split(';'), levels(float(sys.argv[1]), float(sys.argv[2]), fills, ghz, looks, float(opt.get('RADIUS', .2)), count, float(opt.get('REACH', 6)), coat=[complex(v) if i else float(v) for i, v in enumerate(opt['COAT'].split(','))] if 'COAT' in opt else None)):
                for pol in ('VV', 'HH'): print(f'{ghz:4g} GHz, {name}, {count} modes {pol}'.ljust(41) + ''.join('%7.1f' % v for v in out[pol]), flush=True)
