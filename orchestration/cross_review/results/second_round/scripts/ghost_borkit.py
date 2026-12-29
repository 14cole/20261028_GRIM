"""Bodies of revolution: solves, and my own Mie series for layered spheres (nothing from GHOST)."""
from ghost_kit import *


def sphere(radii, media, core, ghz):
    """Backscatter amplitude A with sigma = 4 pi |A|^2 of concentric spheres. radii inside out; media of the layers; core 'pec', ('z', ohm), (eps, mu)."""
    k0 = 2 * math.pi * ghz * 1e9 / C0
    x0 = k0 * radii[-1]
    top = int(x0 + 6 * x0 ** (1 / 3) + 14)
    def psi(n, x): return x * sp.spherical_jn(n, x), sp.spherical_jn(n, x) + x * sp.spherical_jn(n, x, True)
    def chi(n, x): return x * sp.spherical_yn(n, x), sp.spherical_yn(n, x) + x * sp.spherical_yn(n, x, True)
    total = 0j
    for n in range(1, top + 1):
        R = {}
        for mode in ('TE', 'TM'):
            r = radii[0]
            if core == 'pec': u, q = (0., 1.) if mode == 'TE' else (1., 0.)
            elif core[0] == 'z':
                z = core[1] / ETA0; u, q = 1., 1j * k0 * (1 / z if mode == 'TE' else z)
            else:
                e, m = core; k = k0 * np.sqrt(complex(e) * complex(m)); f, d = psi(n, k * r); u, q = 1., k * d / f / (m if mode == 'TE' else e)
            for (e, m), a, b in zip(media, radii, radii[1:]):
                k = k0 * np.sqrt(complex(e) * complex(m)); w = m if mode == 'TE' else e
                J, dJ = psi(n, k * a); Y, dY = chi(n, k * a); s = q * w / k            # wronskian psi chi' - psi' chi = 1
                A, B = u * dY - s * Y, s * J - u * dJ
                J, dJ = psi(n, k * b); Y, dY = chi(n, k * b)
                u, q = A * J + B * Y, k * (A * dJ + B * dY) / w
            J, dJ = psi(n, x0); Y, dY = chi(n, x0); X, dX = J - 1j * Y, dJ - 1j * dY
            R[mode] = -(k0 * dJ * u - q * J) / (k0 * dX * u - q * X)
        total += (-1) ** n * (2 * n + 1) * (R['TM'] - R['TE'])
    return total / (2 * k0)


def bor(snap, ghz, angles, certified=False, options=None, **more):
    from ghost_backend.bor import dispatch
    f = dispatch.solve_monostatic_rcs_bor_certified if certified else dispatch.solve_monostatic_rcs_bor
    began = time.time()
    if options: more['execution_options'] = options
    r = f(snap, [ghz] if np.isscalar(ghz) else list(ghz), list(map(float, angles)), geometry_units='meters', **more)
    out = {}
    for p in ('VV', 'HH'):
        rows = r['co_solved_samples'][p]
        out[p] = np.array([complex(x['rcs_amp_real'], x['rcs_amp_imag']) for x in rows])
    out['meta'], out['raw'], out['seconds'] = r['metadata'], r, time.time() - began
    return out


def dbsm(a): return 10 * np.log10(np.maximum(4 * math.pi * abs(np.asarray(a)) ** 2, 1e-30))


def arc(radius, count, center=0., start=0., stop=180.):
    """Half circle from the +z pole to the -z pole as (rho, z)."""
    t = np.radians(np.linspace(start, stop, count + 1))
    p = np.column_stack((radius * np.sin(t), center + radius * np.cos(t)))
    p[abs(p[:, 0]) < 1e-12 * radius, 0] = 0.
    return p
