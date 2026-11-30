"""Scalar Dirichlet screen [-1,1] in free space; time dependence exp(-i wt)."""
import numpy as np
from scipy import linalg, special
from scipy.fft import idct
from numpy.polynomial.chebyshev import chebvander


def nodes(size):
    return (np.arange(size) + 0.5) * np.pi / size


def single_layer(k, target_t, integration_t):
    """Cosine log-product quadrature acting on q(t)=sigma(cos(t))*sin(t)."""
    n = len(integration_t)
    harmonics = np.arange(n)
    c = np.cos(target_t[:, None] * harmonics[None, :])
    c[:, 0] = -np.log(2)
    c[:, 1:] /= -harmonics[None, 1:]
    wlog = np.pi * idct(c, type=2, axis=1, norm="backward")
    # idct input has constant coefficient weight 1/(2n), all the others 1/n.
    wlog *= 2
    difference = np.abs(np.cos(target_t[:, None]) - np.cos(integration_t[None, :]))
    distance = np.where(difference == 0.0, 1.0, difference)
    harg = k * distance
    j0, y0 = special.j0(harg), special.y0(harg)
    green = 0.25j*j0 - 0.25*y0
    smooth = green + j0*np.log(distance)/(2*np.pi)
    coincident = difference == 0.0
    smooth[coincident] = 0.25j - (np.euler_gamma + np.log(k/2))/(2*np.pi)
    j0[coincident] = 1.0
    return np.pi/n * smooth - wlog*j0/(2*np.pi)


def edge_basis(t, k, degree):
    x = np.cos(t)
    out = []
    for sign in (1, -1):
        u = (1 + sign*x)/2  # distance from the launching endpoint / screen length
        mapped = 2 * np.log1p(k*u)/np.log1p(k) - 1
        envelope = np.sqrt(1-u)[:, None] * chebvander(mapped, degree)
        out.append(envelope * np.exp(1j*sign*k*x)[:, None])
    return np.hstack(out)


def incident(t, k, angles):
    return np.exp(1j*k*np.cos(t)[:, None]*np.cos(angles)[None, :])


def run(k, method, degree, n, angles, oversample=3, rcond=1e-12):
    ti = nodes(n)
    inc = incident(ti, k, angles)
    if method == "nystrom":
        a = single_layer(k, ti, ti)
        coef = linalg.solve(a, -inc, assume_a="gen", check_finite=False)
        numerical_rank = n
        density = coef
        condition = None
        rows = n
    else:
        m = 2*(degree+1)
        rows = oversample*m
        tc = nodes(rows)
        s = single_layer(k, tc, ti)
        if method in ("hna", "no_po"):
            b = edge_basis(ti, k, degree)
        else:
            b = chebvander(np.cos(ti), m-1)
        a = s @ b
        rhs = -incident(tc, k, angles)
        if method in ("hna", "po_only", "polynomial_po"):
            po = 2j*k * np.abs(np.sin(angles))[None,:] * np.sin(ti)[:,None] * inc
            rhs -= s @ po
        else:
            po = np.zeros_like(inc)
        if method == 'po_only':
            coef = None
            density = po
            numerical_rank = 0
            condition = None
        else:
            coef, _, numerical_rank, sing = linalg.lstsq(a, rhs, cond=rcond, lapack_driver='gelsd', check_finite=False)
            density = po + b @ coef
            condition = float(sing[0]/sing[-1])
    # Backscatter amplitude before common Green-function radiation prefactor.
    ff = np.pi/n * np.sum(inc * density, axis=0)
    return dict(t=ti, density=density, coefficients=coef, field=ff, rank=int(numerical_rank),condition=condition,rows=rows)
