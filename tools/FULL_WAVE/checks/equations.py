"""Modal prototypes. These isolate equation conditioning from triangle errors.

The state in each polarization is [u, u'/material], prime in k0*r.
TE uses material=mu, TM uses eps. Only small loss is used here since the
regular/singular basis is ill-scaled in highly absorbing media.
"""
from time import perf_counter
import sys
import numpy as np
from scipy.special import spherical_jn, spherical_yn
from scipy.linalg import solve_banded
from .metrics import score, report


def radial(n, x, eps=1., mu=1., kind='tm'):
    index = np.sqrt(complex(eps*mu))
    p = eps if kind == 'tm' else mu
    z = index*np.asarray(x)
    j, y = spherical_jn(n, z), spherical_yn(n, z)
    dj = j+z*spherical_jn(n, z, True)
    dy = y+z*spherical_yn(n, z, True)
    r = np.stack([z*j, index*dj/p], -1)
    h = r-1j*np.stack([z*y, index*dy/p], -1)
    return r, h


def det(a, b):
    return a[..., 0]*b[..., 1]-a[..., 1]*b[..., 0]


def project(r, h):
    return r[..., :, None]*np.stack([h[..., 1], -h[..., 0]], -1)[..., None, :]/det(r, h)[..., None, None]


def transmission(x, eps, mu, method, noise=0.):
    """Two-trace system. The exact solution is r0 - a*h0."""
    n = np.arange(1, 16)[:, None]
    total = 0j
    worst = 1.
    rng = np.random.default_rng(4)
    for kind, sign in [('tm', 1), ('te', -1)]:
        a, b = radial(n, x, kind=kind)
        c, d = radial(n, x, eps, mu, kind)
        if method == 'exact':
            coeff = det(a, c)/det(b, c)
        else:
            interior0 = project(a, b)
            exterior1 = project(d, c)
            if method == 'muller':
                # Weight each row to cancel the leading high-order symbol.
                p = eps if kind == 'tm' else mu
                weight = np.diag([1/p, p])
            elif method == 'pmchwt':
                weight = -np.eye(2)
            elif method == 'mixed':
                weight = -np.exp(-1j*np.pi/12)*np.eye(2)
            else:
                raise ValueError(method)
            mat = interior0 + weight @ exterior1
            worst = max(worst, float(np.linalg.cond(mat).max()))
            perturb = rng.normal(size=mat.shape)+1j*rng.normal(size=mat.shape)
            mat += noise*np.linalg.norm(mat, axis=(-1, -2), keepdims=True)*perturb
            state = np.linalg.solve(mat, a[..., None])[..., 0]
            coeff = (b.conj()*(a-state)).sum(-1)/(abs(b)**2).sum(-1)
        total = total + sign*((-1.)**n*(n+.5)*coeff).sum(0)
    return 1j*total/x, worst


def finite_element(n, x, eps, mu, cells):
    """Radial linear finite elements, exterior matching by the exact DtN.
    Condense all nodes except r=1. Solve for boundary flux per unit trace.
    """
    h = 1./cells
    a = np.arange(cells)*h
    g, w = np.polynomial.legendre.leggauss(6)
    z = .5*(g+1)
    r = a[:, None]+h*z
    potential = (n*(n+1)/r**2-(eps*mu*x*x))*h*w/2
    m = np.column_stack([1-z, z])
    elements = np.einsum('cq,qi,qj->cij', potential, m, m) + np.array([[1, -1], [-1, 1]])/h
    band = np.zeros((3, cells-1), complex)
    band[1] = elements[:-1, 1, 1]+elements[1:, 0, 0]
    band[0, 1:] = band[2, :-1] = elements[1:-1, 0, 1]
    rhs = np.zeros(cells-1, complex)
    rhs[-1] = -elements[-1, 0, 1]
    u = solve_banded((1, 1), band, rhs)
    return (elements[-1, 1, 1]+u[-1]*elements[-1, 1, 0])/x


def fem(x, eps, mu, cells):
    field = np.zeros(len(x), complex)
    for n in range(1, 16):
        flux = np.array([finite_element(n, size, eps, mu, cells) for size in x])
        for kind, sign, p in [('tm', 1, eps), ('te', -1, mu)]:
            a, b = radial(n, x, kind=kind)
            c = np.stack([np.ones(len(x)), flux/p], -1)
            field += sign*(-1.)**n*(n+.5)*det(a, c)/det(b, c)
    return 1j*field/x


def conductor(x, share):
    """Amplification of a fixed additive error in each modal EFIE/CFIE.

    Eliminate all but the scalar boundary current. Test its interior
    Calderon residual with the electric trace plus j times the magnetic.
    PEC has zero derivative (TM) or zero value (TE). Use scaled rows.
    """
    n = np.arange(1, 16)[:, None]
    field = 0j
    min_pivot = np.inf
    for kind, sign, q in [('tm', 1, 1), ('te', -1, 0)]:
        a, b = radial(n, x, kind=kind)
        pivot = (1-share)*a[..., q]+1j*share*a[..., 1-q]
        pivot = pivot*b[..., q]/det(a, b)
        min_pivot = min(min_pivot, float(abs(pivot).min()))
        exact = a[..., q]/b[..., q]
        coeff = exact*pivot/(pivot+1e-4*(1+1j))
        field += sign*((-1.)**n*(n+.5)*coeff).sum(0)
    return 1j*field/x, min_pivot


def main(group):
    if group == 'conductor':
        x = np.linspace(2.7, 2.8, 5001)
        n = np.arange(1, 16)[:, None]
        a, b = radial(n, x)
        ref = (1j/x)*np.sum((-1.)**n*(n+.5)*(a[..., 1]/b[..., 1]-a[..., 0]/b[..., 0]), 0)
        for weight in [0., .01, .03, .05, .5, 1.]:
            start = perf_counter()
            f, pivot = conductor(x, weight)
            report('modal_pec', start, share=weight, minimum_pivot=pivot,
                   perturbation=1.e-4, **score(f, ref))
        return
    for eps in [1.05, 3., 12., 30.-.001j]:
        sizes = np.linspace(.25, 5, 200 if group != 'fe' else 30)
        ref, _ = transmission(sizes, eps, 1., 'exact')
        if group == 'fe':
            for cells in (12, 48, 192):
                start = perf_counter()
                f = fem(sizes, eps, 1., cells)
                report('FE_BI_radial', start, eps=str(eps), cells=cells, **score(f, ref))
            continue
        for method in ('pmchwt', 'muller', 'mixed'):
            for noise in (0., 1.e-4):
                start = perf_counter()
                f, cond = transmission(sizes, eps, 1., method, noise)
                report(method, start, eps=str(eps), perturbation=noise,
                       max_condition=cond, **score(f, ref))


if __name__ == '__main__':
    main(sys.argv[1])
