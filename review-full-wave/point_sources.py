"""A 3D control without any symmetry reduction. Radial electric and magnetic dipoles."""

from check import angles
from outgoing import az, k, la, np, pi, z


def grid(n, rotation):
    i = np.arange(n)
    v = 1 - 2 * (i + 0.5) / n
    p = i * pi * (3 - np.sqrt(5)) + rotation
    axis = np.c_[np.cos(p) * np.sqrt(1 - v * v), np.sin(p) * np.sqrt(1 - v * v), v]
    phi = np.c_[-np.sin(p), np.cos(p), 0 * v]
    return axis, np.cross(phi, axis), phi


def solve3d(radius, n, rho=0.29, look=az):
    a, t, b = grid(2 * n, 0.2)
    dip = grid(n, 1.6)[0]
    src = rho * radius * dip
    cos = a @ dip.T
    d = radius * np.sqrt(1 + rho**2 - 2 * rho * cos)
    v = 1 / (k * d)
    G = np.exp(1j * k * d) / (4 * pi * d)
    # Tangential components of the dipole electric field and its curl.
    C = G * (
        1
        + 1j * v
        - v * v
        - (3 * v * v - 1 - 3j * v) * rho * (cos - rho) * (radius / d) ** 2
    )
    D = G * (1 + 1j * v) * radius / d
    u, w = t @ dip.T, b @ dip.T
    # h = D n cross dip, dual fields (-h,E)
    A = np.block(
        [[u * (C + z * D), w * (D + z * C)], [w * (C + z * D), -u * (D + z * C)]]
    )
    s, h, v = angles(look)
    s = s.repeat(2, axis=0)
    e = np.stack([h, v], axis=1).reshape(-1, 3)
    h = np.cross(-s, e)
    phase = np.exp(-1j * k * radius * (a @ s.T))
    rhs = -np.vstack(
        [(t @ e.T + z * (b @ h.T)) * phase, (b @ e.T - z * (t @ h.T)) * phase]
    )
    x, _, rank, _ = la.lstsq(A, rhs, cond=1e-13, lapack_driver="gelsy")
    res = np.max(la.norm(A @ x - rhs, axis=0) / la.norm(rhs, axis=0))
    phase = np.exp(-1j * k * (src @ s.T)) / (4 * pi)
    # e dot (-s cross dip) = -h dot dip
    amp = np.sum(phase * ((dip @ e.T) * x[:n] - (dip @ h.T) * x[n:]), axis=0)
    return 4 * pi * abs(amp) ** 2, rank, res
