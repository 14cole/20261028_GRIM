"""Independent PEC sphere multipole reference for the 3-D validation.

Convention: exp(+i omega t), incident exp(+i k d.r), d towards radar,
outgoing exp(-i k r)/r. Returned amplitudes use the same Cartesian
co-polarization on incidence and reception. k is in rad/m, radius in m.
Only NumPy and SciPy are required. Run this file for numerical checks.
"""
import numpy as np
from scipy.special import spherical_jn, spherical_yn, roots_legendre


def _modes(k, radius, extra=0):
    k, radius = float(k), float(radius)
    x = k * radius
    if not (k > 0.0 and radius > 0.0 and np.isfinite(x) and x > 0.0):
        raise ValueError("k and radius must be positive finite scalars")
    # Include several evanescent orders above the transition at n ~ ka.
    last = int(np.ceil(x + 5.0 * np.cbrt(x) + 12.0)) + int(extra)
    n = np.arange(1, last + 1)
    j, y = spherical_jn(n, x), spherical_yn(n, x)
    dj = j + x * spherical_jn(n, x, derivative=True)
    dy = y + x * spherical_yn(n, x, derivative=True)
    a = dj / (dj - 1j * dy)
    b = j / (j - 1j * y)
    return n, a, b


def backscatter(k, radius, *, extra=0):
    """Complex monostatic co-polar amplitude in m. Cross-pol vanishes."""
    n, a, b = _modes(k, radius, extra)
    return complex(np.sum((2*n + 1) * (-1.)**(n+1) * (a-b)) / (2j*k))


def forward(k, radius, *, extra=0):
    """Complex forward scatter in m, observed along incident propagation."""
    n, a, b = _modes(k, radius, extra)
    return complex(np.sum((2*n + 1) * (a+b)) / (2j*k))


def total_scattering(k, radius, *, extra=0):
    """Total integrated scattering cross section in m^2."""
    n, a, b = _modes(k, radius, extra)
    return float((2*np.pi/k**2) * np.sum((2*n+1) * (abs(a)**2+abs(b)**2)))


def scattering_plane(k, radius, mu):
    """Perpendicular and parallel amplitudes in m in scattering-plane bases.

    mu is the cosine of deflection from incident propagation (-d). The
    parallel unit vector at mu=-1 is the negative of its incident value.
    """
    n, a, b = _modes(k, radius)
    mu = np.asarray(mu, dtype=float)
    previous, current = np.zeros_like(mu), np.ones_like(mu)
    perp, para = np.zeros_like(mu, complex), np.zeros_like(mu, complex)
    for order, an, bn in zip(n, a, b):
        tau = order * mu * current - (order+1) * previous
        factor = (2*order+1) / (order*(order+1)*1j*k)
        perp += factor * (an*current + bn*tau)
        para += factor * (an*tau + bn*current)
        previous, current = current, ((2*order+1)*mu*current - (order+1)*previous)/order
    return perp, para


def self_test():
    # Input radius is arbitrary at a fixed size parameter. Repeat the
    # normalization check at a different scale.
    radius = 0.137
    print("ka  Re(Fback/a)  Im(Fback/a)  sigma_back/(pi*a^2)  Csca/(pi*a^2)")
    mx_optical = mx_quad = mx_trunc = 0.0
    for x in [1e-4, 0.03, 0.1, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 10, 50, 100]:
        k = x/radius
        fb, ff = backscatter(k, radius), forward(k, radius)
        cs = total_scattering(k, radius)
        opt = -4*np.pi*ff.imag/k
        n, a, b = _modes(k, radius)
        # Separate check with direct angular integration. For a sphere the
        # azimuth integral of a linearly polarized pattern is pi times the
        # sum of the two scattering-plane intensity patterns.
        mu, w = roots_legendre(len(n)+5)
        p, q = scattering_plane(k, radius, np.r_[-1., 1., mu])
        integral = np.pi * (w @ (abs(p[2:])**2+abs(q[2:])**2))
        mx_optical = max(mx_optical, abs(opt/cs-1))
        mx_quad = max(mx_quad, abs(integral/cs-1))
        mx_trunc = max(mx_trunc, abs(backscatter(k, radius, extra=10)/fb-1))
        np.testing.assert_allclose([p[0], -q[0], p[1], q[1]],
                                   [fb, fb, ff, ff], rtol=2e-11, atol=0.)
        np.testing.assert_allclose(fb/radius, backscatter(x, 1), rtol=1e-11, atol=0.)
        np.testing.assert_allclose(a.real, abs(a)**2, atol=1e-15)
        np.testing.assert_allclose(b.real, abs(b)**2, atol=1e-15)
        print(f"{x:.6g} {fb.real/radius:.12g} {fb.imag/radius:.12g} "
              f"{4*abs(fb/radius)**2:.12g} {cs/(np.pi*radius**2):.12g}")
    print("maximum relative residuals, optical / angular / +10 orders",
          mx_optical, mx_quad, mx_trunc)
    assert mx_optical < 1e-12 and mx_quad < 1e-9 and mx_trunc < 1e-10
    x = 1e-4
    np.testing.assert_allclose(backscatter(x, 1), 1.5*x*x, rtol=1e-7)
    np.testing.assert_allclose(forward(x, 1), .5*x*x, rtol=1e-7)
    np.testing.assert_allclose(total_scattering(x, 1), (10*np.pi/3)*x**4,
                               rtol=1e-7)
    x = 100.
    np.testing.assert_allclose(backscatter(x, 1), -.5*np.exp(2j*x), rtol=.006)
    np.testing.assert_allclose(total_scattering(x, 1), 2*np.pi, rtol=.005)
    print("All checks passed.")


if __name__ == "__main__":
    self_test()
