"""Independent dense, double precision Galerkin calculation for small meshes.

Use a conforming mesh in meters. Uniform exterior. No geometry conditioning,
symmetry or fast kernels. The slow route integrates even the singular cell
by reducing powers of distance to boundary terms and solid angles.
"""
import numpy as np
from scipy.linalg import solve
from scipy.sparse import coo_matrix

C = 299792458.
ETA = 376.730313668


def rules(n, grade=False):
    """Weights sum to one. With grading, cluster near all three edges."""
    z, w = np.polynomial.legendre.leggauss(n)
    a, b = np.meshgrid((z + 1) / 2, (z + 1) / 2)
    a, b, w = a.ravel(), b.ravel(), np.outer(w, w).ravel() / 4
    if not grade:
        return np.stack([1-a, a*(1-b), a*b], 1), 2*a*w
    u, v = a*a, (1 - np.cos(np.pi*b))/2
    w *= 2*(1-u)*2*a*np.pi*np.sin(np.pi*b)/2
    p = u[:, None]/3 + np.stack([0*u, (1-u)*(1-v), (1-u)*v], 1)
    return np.vstack([np.roll(p, i, axis=1) for i in range(3)]), np.tile(w/3, 3)


def incidence(t):
    """Unit flux across shared edges. K touching faces give K-1 functions."""
    v, ids = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    edges = {}
    for i, tri in enumerate(ids):
        for j in range(3):
            edge = tuple(sorted(np.delete(tri, j)))
            edges.setdefault(edge, []).append(3*i+j)
    rows = [(side[0], x) for side in edges.values() for x in side[1:]]
    if not rows:
        raise ValueError('Reference mesh has no shared edges')
    return coo_matrix((np.tile([1., -1.], len(rows)),
                       (np.ravel(rows), np.repeat(np.arange(len(rows)), 2))),
                      shape=(3*len(t), len(rows))).tocsr()


def incident(t, k, directions, polarization, n=6):
    q, w = rules(n)
    x = q @ t
    phase = np.exp(1j*k*(x @ directions.T))
    moments = np.einsum('tql,q,tqd->tld', phase, w, x)
    basis = moments[:, None] - t[:, :, None]*np.einsum('tql,q->tl', phase, w)[:, None, :, None]
    return np.einsum('abld,ld->abl', basis, polarization).reshape(-1, len(directions))/2


def potential(x, tri, k, terms=22):
    """Integrate exp(-ikR)/R and its first moment about the projection.

    x is (pairs, points, 3), tri is (pairs, 3, 3). Series intended for
    |kR| below about 4. I_p = (sum edge_distance L_p + p h² I_{p-2})/(p+2).
    """
    e = np.roll(tri, -1, axis=1) - tri
    lengths = np.linalg.norm(e, axis=2)
    tangent = e / lengths[..., None]
    n = np.cross(e[:, 0], e[:, 1])
    double_area = np.linalg.norm(n, axis=1)
    n /= double_area[:, None]
    outward = np.cross(tangent, n[:, None])
    delta = tri[:, None] - x[:, :, None]
    h = -np.einsum('bqi,bi->bq', delta[:, :, 0], n)
    h2 = h*h
    right = np.einsum('bqei,bei->bqe', delta, outward)
    left = np.einsum('bqei,bei->bqe', delta, tangent)
    end = left + lengths[:, None]
    d2 = right*right + h2[..., None]
    r = np.linalg.norm(delta, axis=3)
    s = np.roll(r, -1, axis=2)
    d = np.sqrt(np.maximum(d2, 1.e-100))
    lm = np.arcsinh(end/d) - np.arcsinh(left/d)
    det = abs(h)*double_area[:, None]
    den = np.prod(r, axis=2) + np.einsum('bqei,bqei,bqe->bq', delta,
                                         np.roll(delta, -1, axis=2), np.roll(r, 1, axis=2))
    angle = 2*np.arctan2(det, den)
    previous = [None, (right*lm).sum(2) - abs(h)*angle]
    lines = [lengths[:, None], lm]
    scalar = 0j
    vector = 0j
    factor = 1.
    rpow, spow = 1., 1.
    for p in range(-1, terms):
        parity = p % 2
        if p >= 0:
            previous[parity] = ((right*lines[parity]).sum(2)
                                + (p*h2*previous[parity] if p else 0.))/(p+2)
        rpow, spow = rpow*r, spow*s
        lines[parity] = (end*spow - left*rpow + (p+2)*d2*lines[parity])/(p+3)
        scalar += factor*previous[parity]
        vector += (factor/(p+2))*lines[parity]
        factor = factor*(-1j*k)/(p+2)
    vector = np.einsum('bqe,bei->bqi', vector, outward)
    proj = x - h[..., None]*n[:, None]
    return scalar, proj*scalar[..., None] + vector, double_area/2


def element_pairs(t, i, j, k, order, near):
    q, w = rules(order, grade=near)
    x = q @ t[i]
    if near:
        scalar, vector, area = potential(x, t[j], k, terms=28)
        scalar /= area[:, None]
        vector /= area[:, None, None]
    else:
        y = q @ t[j]
        r = np.linalg.norm(x[:, :, None] - y[:, None], axis=-1)
        green = (np.exp(-1j*k*r)/r)*w
        scalar, vector = green.sum(2), green @ y
    left = x[:, :, None] - t[i, None]
    right = vector[:, :, None] - t[j, None]*scalar[:, :, None, None]
    result = np.einsum('bqai,bqdi,q->bad', left, right, w)/4
    return 1j*k/(4*np.pi)*(result - (scalar @ w)[:, None, None]/k**2)


def matrix(t, k, order=6, far=4, sheet=0):
    """Normalized electric field operator in impedance units of eta0."""
    d = np.linalg.norm(np.roll(t, 1, 1)-t, axis=2).max(axis=1)
    if abs(k)*d.max() > 1.65:
        raise ValueError('Refine the reference mesh (longest side times |k| exceeds 1.65)')
    ctr = t.mean(axis=1)
    row, col = np.triu_indices(len(t))
    dist = np.linalg.norm(ctr[row]-ctr[col], axis=1)
    close = dist < 1.65*np.maximum(d[row], d[col])
    z = np.empty((len(t), 3, len(t), 3), complex)
    for mask, count, batch in [(close, order, 64), (~close, far, 128)]:
        ids = np.flatnonzero(mask)
        for first in range(0, len(ids), batch):
            idx = ids[first:first+batch]
            i, j = row[idx], col[idx]
            a = element_pairs(t, i, j, k, count, mask is close)
            if mask is close:
                other = element_pairs(t, j, i, k, count, True)
                a = (a + other.transpose(0, 2, 1))/2
            z[i, :, j, :] = a
            z[j, :, i, :] = a.transpose(0, 2, 1)
    if np.any(sheet):
        q, w = rules(3)
        area = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)/2
        p = (q @ t)[:, :, None]-t[:, None]
        mass = np.einsum('q,bqai,bqdi->bad', w, p, p)
        ix = np.arange(len(t))
        z[ix, :, ix, :] += mass*(sheet/(4*ETA*area))[:, None, None]
    a = incidence(t)
    return a.T @ z.reshape(3*len(t), -1) @ a


def fields(t, ghz, r, pol, receive=None, **options):
    k = 2*np.pi*ghz*1e9/C
    a = incidence(t)
    b = a.T @ incident(t, k, r, pol)
    u = solve(matrix(t, k, **options), b)
    out = b if receive is None else a.T @ incident(t, k, *receive)
    return (-1j*k/(4*np.pi))*np.sum(out*u, axis=0)
