"""What a very small metal half sphere on a curved skin returns, exactly: on a metal or thinly coated sphere, on an endless cylinder of the same kinds, and on a flat skin.

Written for these reviews, independent of GRIM and GHOST, exp(+jwt). The field that a plane wave makes on the skin is a series (Mie for the sphere, Hankel functions for the
cylinder, also at a slant). A part that is small against the wavelength answers with a dipole across the skin and one along it, and by reciprocity its return holds the skin's field twice, once
for the way in and once for the way out. ``python exact_small.py`` checks the fields against the flat skin and, at the horizon, against Fock's constants 1.3990 and 0.7758.
"""
import numpy as np
from scipy.special import hankel2, h2vp, jv, jvp, spherical_jn, spherical_yn


def orders(x): return int(np.ceil(x + 14 * x ** (1 / 3) + 14))


def sphere(ka, theta, zeta=0.):
    """At the angle theta from the point that faces the radar, on a skin of the impedance zeta (in 377 ohm). E0 = eta H0 = 1, without the phase of the way there.
    Returns H and E_r for E in the plane of incidence, and H for E square to it (this H lies along the way the wave travels)."""
    theta = np.atleast_1d(np.asarray(theta, float)); n = np.arange(1, orders(ka) + 1); c, s = np.cos(theta), np.sin(theta)
    h = spherical_jn(n, ka) - 1j * spherical_yn(n, ka); dh = spherical_jn(n, ka, True) - 1j * spherical_yn(n, ka, True); xi, dxi = ka * h, h + ka * dh
    u, dv = -1j / (dxi - 1j * zeta * xi), 1j / (xi + 1j * zeta * dxi)
    pi = np.zeros((len(n) + 1, len(theta))); pi[1] = 1.
    for k in range(2, len(n) + 1): pi[k] = ((2 * k - 1) * c * pi[k - 1] - k * pi[k - 2]) / (k - 1)
    tau = n[:, None] * c * pi[1:] - (n[:, None] + 1) * pi[:-1]; pi = pi[1:]
    w = 1j ** ((n - 1) % 4) * (2 * n + 1) / (n * (n + 1)); back = np.exp(-1j * ka * c)
    he = (w * dv) @ pi + 1j * ((w * u) @ tau); hh = (w * dv) @ tau + 1j * ((w * u) @ pi); er = (w * n * (n + 1) * u) @ pi * s
    return he / ka * back, er / ka ** 2 * back, hh / ka * back


def flat(theta, zeta=0.):
    c, s = np.cos(theta), np.sin(theta); v = 2 * c / (c + zeta) if zeta else np.full_like(c, 2.); return v, s * v, 2 * c / (1 + zeta * c)


def cylinder(ka, phi, alpha, zeta=0.):
    """At the angle phi around the axis from the side that faces the radar; the wave comes at the angle alpha to the axis (90 degrees: square to it), on a skin of the impedance zeta.
    For E in the plane of the axis (tm) and for E square to that plane (te): H along the axis, H around it, E out of the skin, without the phase of the way there."""
    phi = np.atleast_1d(np.asarray(phi, float)); x = ka * np.sin(alpha); n = np.arange(-orders(x), orders(x) + 1); beta, kc = -np.cos(alpha), np.sin(alpha) ** 2
    turn = np.exp(1j * np.outer(n, phi)) * (1j ** (np.abs(n) % 4))[:, None]; back = np.exp(-1j * x * np.cos(phi)); h, dh = hankel2(np.abs(n), x), h2vp(np.abs(n), x)
    if zeta:
        # E and H along the axis are s (e J + a H) and s (m J + b H); on the skin E along it is zeta H around it, and E around it is -zeta H along it.
        s, j, dj = np.sin(alpha), jv(np.abs(n), x), jvp(np.abs(n), x); g, c = dh / h, 1j * n * beta / ka; answer = []
        a11, a12, a21, a22 = 1 + zeta * 1j / s * g, zeta * 1j / kc * c, -1j / kc * c, 1j / s * g + zeta; d = a11 * a22 - a12 * a21
        for e, m in ((1., 0.), (0., 1.)):
            r1, r2 = -(e * j + zeta * 1j / kc * (s * e * dj + c * m * j)), 1j / kc * (c * e * j - s * m * dj) - zeta * m * j; a, b = (r1 * a22 - r2 * a12) / d, (a11 * r2 - a21 * r1) / d
            hz, slope = s * (m * j + b), kc * (e * dj + a * g)
            answer.append(np.array([hz @ turn, -1j / kc * (slope + c * hz) @ turn, -1j / kc * (beta * slope + 1j * n / ka * hz) @ turn]) * back)
        return tuple(answer)
    slope = kc * (2j / (np.pi * x) / h) @ turn                                                   # of E along the axis, out from the skin
    along, around = np.sin(alpha) * (-2j / (np.pi * x) / dh) @ turn, np.sin(alpha) * (1j * n * -2j / (np.pi * x) / dh) @ turn / ka
    return np.array([0 * slope, -1j / kc * slope, -1j / kc * beta * slope]) * back, np.array([along, -1j / kc * beta * around, -1j / kc * around]) * back


def unit(v): return v / np.linalg.norm(v, axis=-1, keepdims=True)


def small_part(kind, ka, looks, v, h, normal, axis=None, zeta=0.):
    """The return of a half sphere of k b = 1, times (k b)^3 for a small one: (look, [vv, hh, vh]) for looks toward the radar with the polarizations v and h.
    normal: out of the skin at the part. axis: that of the cylinder. A look below the part's horizon gets the field that creeps there."""
    looks, normal = np.asarray(looks, float), unit(np.asarray(normal, float)); answer = np.zeros((len(looks), 3), complex)
    for i, (k, pv, ph) in enumerate(zip(looks, v, h)):
        turn = np.arccos(np.clip(k @ normal, -1, 1))
        if kind == 'cylinder':
            a = unit(np.asarray(axis, float)); alpha = np.arccos(np.clip(k @ a, -1, 1)); face = k - (k @ a) * a; phi = np.arctan2(np.cross(face, normal) @ a, face @ normal)
            tm, te = cylinder(ka, [phi], alpha, zeta); around = np.cross(a, normal); e_tm, e_te = unit(a - (a @ k) * k), np.cross(k, a) / np.sin(alpha)
            field = lambda p: ((p @ e_tm) * tm + (p @ e_te) * te)[:, 0]; at = [field(p) for p in (pv, ph)]; out = [f[2] for f in at]; along = [f[0] * a + f[1] * around for f in at]
        else:
            he, er, hh = (x[0] for x in (sphere(ka, [turn], zeta) if kind == 'sphere' else flat(np.array([turn]), zeta)))
            across = unit(np.cross(normal, k)) if turn > 1e-9 else unit(np.cross(normal, [.3, .5, .7])); way = np.cross(across, normal); inside = np.cross(across, k)    # the way along the skin; E in the plane of incidence
            h_in = np.cross(-k, inside)                                                           # H of the wave whose E lies in the plane; that of the other one lies along the way
            along = [(p @ inside) * he * h_in + (p @ across) * hh * way for p in (pv, ph)]; out = [(p @ inside) * er for p in (pv, ph)]
        answer[i] = [out[p] * out[q] / 2 + along[p] @ along[q] / 4 for p, q in ((0, 0), (1, 1), (0, 1))]
    return answer


if __name__ == '__main__':
    np.set_printoptions(precision=4, suppress=True, linewidth=180); t = np.radians([0, 30, 60, 80, 85, 90, 95, 100]); m = lambda ka: (ka / 2) ** (1 / 3)
    for ka in (5., 20., 100., 400.):
        a, b = sphere(ka, t), flat(t); print(f'sphere ka {ka:.0f}: H over flat, E in the plane  ', np.abs(a[0] / b[0])); print('            E out of the skin over flat     ', np.abs(a[1][1:] / b[1][1:])); print('            H over 2, E square to the plane ', np.abs(a[2]) / 2)
    for ka in (100., 1000., 4000.):
        s, (tm, te) = sphere(ka, [np.pi / 2]), cylinder(ka, [np.pi / 2], np.pi / 2)
        print(f'at the horizon, ka {ka:.0f}: sphere H {abs(s[0][0]):.4f}, m H {m(ka) * abs(s[2][0]):.4f}; cylinder H {abs(te[0][0]):.4f}, m H {m(ka) * abs(tm[1][0]):.4f}; Fock 1.3990 and 0.7758')
    # A huge cylinder and a huge sphere are flat: the three answers for looks all around, at a slant to the axis too, must agree.
    rng = np.random.default_rng(1); k = unit(rng.normal(size=(400, 3))); n = np.array([1., 0, 0]); k = k[(k @ n > .5) & (np.abs(k[:, 1]) < .95)]; v = unit(np.array([0, 0, 1.]) - k[:, 2:] * k); h = np.cross(v, k)
    f = small_part('flat', 0, k, v, h, n)
    for kind, more in (('sphere', {}), ('cylinder', dict(axis=[0, 1., 0]))): g = small_part(kind, 3000., k, v, h, n, **more); print(f'{kind} of ka 3000 against the flat skin, {len(k)} looks up to 60 degrees from straight on: largest difference {np.abs(g - f).max():.4f} of {np.abs(f).max():.2f}')
