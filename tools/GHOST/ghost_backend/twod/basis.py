"""Continuous nodal polynomial bases on the unchanged straight input geometry.

Endpoints are always the first two local nodes. Interior nodes belong to one
element, so enrichment never joins distinct material interfaces at a junction.
"""
from functools import lru_cache
from math import factorial
import numpy as np
from ghost_backend.execution.options import option


@lru_cache(maxsize=4)
def abscissae(degree):
    if degree not in (1, 2, 3):
        raise ValueError('Boundary polynomial degree must be 1, 2 or 3.')
    result = np.array([0., 1.] + [i / degree for i in range(1, degree)])
    result.flags.writeable = False
    return result


@lru_cache(maxsize=4)
def coefficients(degree):
    x = abscissae(degree)
    result = np.linalg.inv(np.vander(x, degree + 1, increasing=True))
    result.flags.writeable = False
    return result


def values(x, degree=1, derivative=False):
    x = np.asarray(x, float)
    c = coefficients(degree)
    if derivative:
        c = c[1:] * np.arange(1, degree + 1)[:, None]
    return np.polynomial.polynomial.polyval(x, c).T


@lru_cache(maxsize=4)
def derivative_matrix(degree):
    result = values(abscissae(degree), degree, True)
    result.flags.writeable = False
    return result


def mesh_degree(mesh):
    return len(mesh.elements[0].node_ids) - 1 if mesh.elements else 1


def enrich(mesh, stats=None):
    """Add interior interpolation nodes while preserving endpoint signatures."""
    degree = option('basis_order', 1)
    if degree == 1:
        return mesh, stats
    from ghost_backend.twod.geometry import LinearNode, _linear_node_snap_key
    for element in mesh.elements:
        ids = list(element.node_ids)
        for t in abscissae(degree)[2:]:
            point = element.p0 + t * (element.p1 - element.p0)
            ids.append(len(mesh.nodes))
            mesh.nodes.append(LinearNode(point, _linear_node_snap_key(point)))
        element.node_ids = tuple(ids)
    if stats is not None:
        stats = dict(stats, polynomial_degree=degree, enriched_nodes=len(mesh.nodes))
    return mesh, stats


def mass_block(element):
    degree = len(element.node_ids) - 1
    return element.length * _reference_mass(degree)


@lru_cache(maxsize=4)
def _reference_mass(degree):
    q, w = np.polynomial.legendre.leggauss(degree + 1)
    phi = values((q + 1) / 2, degree)
    mass = (phi.T * (w / 2)) @ phi
    mass.flags.writeable = False
    return mass


@lru_cache(maxsize=32)
def _moment_quadrature(order, degree):
    q, w = np.polynomial.legendre.leggauss(order)
    t = (q + 1) / 2
    phi = values(t, degree)
    for value in (t, w, phi):
        value.flags.writeable = False
    return t, w, phi


def integral_bounds(element):
    """Conservative integral of |basis| for attenuation error accounting."""
    if len(element.node_ids) == 2:
        return np.full(2, element.length*.5)
    c = coefficients(len(element.node_ids) - 1)
    return element.length * np.sum(abs(c) / np.arange(1, len(c) + 1)[:, None], axis=0)


@lru_cache(maxsize=2)
def _integrated_series(degree):
    """Real coefficients of exp(i*u*x) integrated against the left bases.

    On [-1,1], the other endpoint/interior functions are reflections.
    Average x**j is 1/(1+j) for even j and zero for odd j.
    """
    basis = {2: ((0., -.5, .5), (1., 0., -1.)),
             3: ((-1/16, 1/16, 9/16, -9/16), (9/16, -27/16, -9/16, 27/16))}
    return tuple(tuple((-1)**(m//2) / factorial(m) * sum(
        c / (m + j + 1) for j, c in enumerate(poly) if (m + j) % 2 == 0)
        for m in range(25)) for poly in basis[degree])


def _horner(coefficients, x):
    result = coefficients[-1] * x + coefficients[-2]
    for c in coefficients[-3::-1]:
        result *= x
        result += c
    return result


def _short_panel_moments(base, u, degree):
    # |u| <= 1.5. The exponential remainder is at most 1.5**25/25!.
    squared = u*u
    result = np.empty((len(base), degree + 1, base.shape[1]), complex)
    for j, coefficients in zip((0, 2), _integrated_series(degree)):
        real = _horner(coefficients[::2], squared)
        if degree == 2 and j == 2:
            np.multiply(base, real, out=result[:, j])
        else:
            local = real + 1j * (u * _horner(coefficients[1::2], squared))
            np.multiply(base, local, out=result[:, j])
            np.conjugate(local, out=local)
            np.multiply(base, local, out=result[:, j+1])
    return result


def plane_wave_moments(centers, edges, lengths, k, dirs, degree):
    # Gauss order resolves the phase as well as the polynomial; never silently
    # clip the order on explicit, electrically long elements.
    phase_span = abs(float(k)) * np.max(np.linalg.norm(edges, axis=1), initial=0.)
    order = max(12, degree + 3 + int(np.ceil(phase_span)))
    if order > 256:
        raise ValueError('Polynomial excitation needs a finer wavelength mesh.')
    base = np.exp(1j * float(k) * (centers @ dirs.T)) * lengths[:, None]
    z = float(k) * (edges @ dirs.T)
    if degree in (2, 3) and phase_span <= 3. and np.max(np.abs(z), initial=0.) <= 3.:
        return _short_panel_moments(base, .5*z, degree)
    t, w, phi = _moment_quadrature(order, degree)
    result = np.zeros((len(lengths), degree + 1, len(dirs)), complex)
    for i in range(order):
        term = base * np.exp(1j * (t[i] - .5) * z) * (w[i] / 2)
        result += term[:, None, :] * phi[i][None, :, None]
    return result
