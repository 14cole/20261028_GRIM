"""What a very small metal half sphere anywhere on the skin of a metal round body with an end, an edge or a point returns: near the end of a tube, on a cone, on an ogive.

Written for these reviews. The skin's field comes from the surface currents of GHOST's round-body solver (its combined equations, checked in many reviews against Mie series), of which GRIM itself
uses only the far field; by reciprocity the part's return holds that field twice (exact_small.py). ``python exact_round.py CHECKOUT [ZETA]`` checks it against the Mie series on a sphere.
"""
import os, sys
import numpy as np


def panels(corners, wave, per=24, fine=(), least=.004):
    """The outline (radius, height) in panels: ``per`` in a wavelength, shorter toward its corners (turns of more than 10 degrees) and toward the places ``fine``."""
    c = np.array(corners, float); out, ways = [c[0]], np.diff(c, axis=0); ways /= np.linalg.norm(ways, axis=1)[:, None]
    sharp = np.r_[abs(ways[0, 1]) > .02, np.einsum('ij,ij->i', ways[:-1], ways[1:]) < np.cos(np.radians(10)), abs(ways[-1, 1]) > .02]          # a pointed end counts, a flat one doesn't
    for number, (a, b) in enumerate(zip(c[:-1], c[1:])):
        length = np.linalg.norm(b - a); at = 0.
        while at < length * (1 - 1e-9):
            here = a + (b - a) * at / length; near = min([np.linalg.norm(here - np.asarray(f)) for f in fine] + [1e9])
            step = min(wave / per, max(wave / (2.5 * per), .3 * near)); step = min(step, .25 * at + least * wave) if sharp[number] else step; step = min(step, max(least * wave, .25 * (length - at))) if sharp[number + 1] else step; at = min(length, at + step)
            if length - at < .3 * step: at = length
            out.append(a + (b - a) * at / length)
    return np.array(out)


def currents(line, ghz, thetas, places, turns, zeta=0.):
    """eta0 times the current (along the outline from its top to its bottom, and around the body) and the field out of the skin, for a wave of 1 V/m from ``thetas`` (degrees from the axis, in the
    plane of azimuth 0), polarized VV (theta) and HH (phi): (place, theta, turn, polarization, 3). ``places``: (radius, height) on the outline. ``turns``: azimuths of the place in radians. ``zeta``: the skin's impedance over 377 ohm."""
    from ghost_backend.bor import solver as s
    held, plain = {}, s.BorPecSolver.farfield_vv_hh_batch

    def keep(self, m, solutions, thetas_deg, *more, **k):
        held.setdefault('solver', self); held.setdefault('modes', {}).setdefault(int(m), {})[tuple(np.atleast_1d(thetas_deg))] = np.array(solutions); return plain(self, m, solutions, thetas_deg, *more, **k)
    s.BorPecSolver.farfield_vv_hh_batch = keep
    try: result = s.solve_bor(line, ghz * 1e9, np.asarray(thetas, float), 'cfie', workers=1, **(dict(zs=complex(zeta) * 376.730313668) if zeta else {}))
    finally: s.BorPecSolver.farfield_vv_hh_batch = plain
    body, k0 = held['solver'], 2 * np.pi * ghz * 1e9 / 299792458.; g = body.g; turns = np.asarray(turns, float); eta = 376.730313668
    way = np.r_[0, np.cumsum(np.hypot(np.diff(g.rho), np.diff(g.z)))]; answer = np.zeros((len(places), len(thetas), len(turns), 2, 3), complex)
    column = {}                                                   # where each look stands
    for m, batches in held['modes'].items():
        for key, X in batches.items():
            Jt, Jf = body._basis_evaluate(X[:body.Nn]) * eta, body._basis_evaluate(X[body.Nn:]) * eta; rows = [int(np.argmin(np.abs(np.asarray(thetas) - t))) for t in key]
            for i, (r, z) in enumerate(places):
                off = np.hypot(g.rho - r, g.z - z); mid = int(off.argmin()); same = (np.abs(g.trho - g.trho[mid]) < .2) & (np.abs(g.tz - g.tz[mid]) < .2) & (off < .12 * 2 * np.pi / k0); near = np.flatnonzero(same)
                x = (way[near] - way[mid]) + (g.rho[mid] - r) * g.trho[mid] + (g.z[mid] - z) * g.tz[mid]; fit = np.linalg.pinv(np.vander(x, 4, increasing=True))          # a cubic around the place
                t0, f0 = (fit[0] @ J[near] for J in (Jt, Jf)); slope = fit[1] @ (Jt[near] * g.rho[near, None]) / r
                for p in range(2):
                    a, b, c = t0[p::2], f0[p::2], slope[p::2]; even, odd = (np.ones_like(turns), 0 * turns + 0j) if m == 0 else (2 * np.cos(m * turns), 2j * np.sin(m * turns)); e_t, e_f = (even, odd) if p == 0 else (odd, even)
                    out = c[:, None] * e_t + 1j * m * b[:, None] * e_t / r; answer[i, rows, :, p, 0] += a[:, None] * e_t; answer[i, rows, :, p, 1] += b[:, None] * e_f; answer[i, rows, :, p, 2] += 1j / k0 * out
    return answer, result


def small_part(field):
    """The return (…, [VV, HH, VH]) of a half sphere of k b = 1, times (k b)^3 for a small one, from ``currents``. Along the skin H is the current turned by 90 degrees."""
    return np.stack([field[..., p, 2] * field[..., q, 2] / 2 + (field[..., p, 0] * field[..., q, 0] + field[..., p, 1] * field[..., q, 1]) / 4 for p, q in ((0, 0), (1, 1), (0, 1))], -1)


if __name__ == '__main__':
    tree = os.path.abspath(sys.argv[1]); here = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [tree, tree + '/tools/GHOST', here]; sys.dont_write_bytecode = True
    import exact_small
    from ghost_backend.assembly.line_expansion import _pol_unit_vectors
    ghz, radius, zeta = 10., .06, complex(sys.argv[2]) if len(sys.argv) > 2 else 0.; k0 = 2 * np.pi * ghz * 1e9 / 299792458.; a = np.linspace(0, np.pi, 2 * int(12 * k0 * radius / 2) + 1); line = np.c_[radius * np.sin(a), radius * np.cos(a)]; line[[0, -1], 0] = 0.
    thetas, turns = np.arange(10., 171., 20.), np.radians([0., 30., 60., 80., 95., 120.]); at = np.radians(70.); face = np.array([np.sin(at), np.cos(at)])
    got = small_part(currents(line, ghz, thetas, [radius * face], turns, zeta)[0][0]); worst = 0.
    for i, t in enumerate(np.radians(thetas)):
        looks = np.stack([np.sin(t) * np.cos(-turns), np.sin(t) * np.sin(-turns), np.full(len(turns), np.cos(t))], -1); v, h = _pol_unit_vectors(looks); normal = np.array([face[0], 0, face[1]])
        right = exact_small.small_part('sphere', k0 * radius, looks, v, h, normal, zeta=zeta) * np.exp(2j * k0 * radius * looks @ normal)[:, None]; worst = max(worst, np.abs(got[i] - right).max()); top = np.abs(right).max()
    print(f'sphere of k a {k0 * radius:.1f}: largest difference from the Mie series {worst:.4f}, of about {top:.2f}')
