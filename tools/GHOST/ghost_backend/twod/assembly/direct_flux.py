"""Opt-in integration of smooth hypersingular interactions on closed P1 loops."""
import numpy as np


def _cycles(elements, ids, nnodes):
    # A complete hat has one incoming and one outgoing panel. Exclude open,
    # branched and split nodes and changes of interface at the vertex.
    if (len(ids) != nnodes or ids.shape[1] != 2 or
            any(e.seg_type != 3 for e in elements)):
        return None
    if any(np.any(np.bincount(col, minlength=nnodes) != 1) for col in ids.T):
        return None
    outgoing = np.empty(nnodes, np.intp)
    outgoing[ids[:, 0]] = np.arange(nnodes)
    successor = outgoing[ids[:, 1]]
    for e, j in zip(elements, successor):
        other = elements[j]
        if (e.pos_mat, e.neg_mat) != (other.pos_mat, other.neg_mat):
            return None
    xy = np.empty((nnodes, 2))
    xy[ids[:, 0]] = [e.p0 for e in elements]
    if not np.array_equal(xy[ids[:, 1]], [e.p1 for e in elements]):
        return None
    # The normal convention must be consistent along each loop.
    flip = np.asarray([e.tangent[0]*e.normal[1] < e.normal[0]*e.tangent[1]
                       for e in elements])
    if not np.array_equal(flip, flip[successor]):
        return None
    return xy, successor, float(np.linalg.norm(np.ptp(xy, axis=0)))


def plan(elements, ids, lengths, nnodes, masks, wanted, wave, far_ratio, cutoff, prepared):
    """Decide on the full mesh before compact source/observation filtering."""
    from ghost_backend.execution.options import direct_flux_enabled
    if not direct_flux_enabled():
        return None
    longest = float(lengths.max())
    k = complex(wave)
    if not (k.real > 0 and k.imag <= 0 and 0 < abs(k)*longest <= .05):
        return None
    if prepared is None:
        cycles = _cycles(elements, ids, nnodes)
    else:
        if not hasattr(prepared, '_flux_cycles'):
            prepared._flux_cycles = _cycles(elements, ids, nnodes)
        cycles = prepared._flux_cycles
    if cycles is None:
        return None
    xy, successor, extent = cycles
    # No partial source hats, or a cutoff that might omit half a hat.
    if any(use and not np.array_equal(mask, mask[successor])
           for use, mask in zip(wanted, masks)):
        return None
    if -k.imag * extent >= min(32., cutoff if cutoff > 1 else 32.):
        return None
    return xy, longest, max(24., far_ratio + 2.) * max(longest, 1.e-12)


def selection(plan, rows, columns, distance):
    """Choose by node pair, not panel pair. All four terms must agree.

    When every panel center is safely outside (inside) the boundary, avoid
    materializing the full mask. Each midpoint is at most h/2 from its node.
    """
    xy, h, reach = plan
    if distance.max() < reach - 1.01*h:
        return False
    if distance.min() > reach + 1.01*h:
        return True
    left, right = xy[rows], xy[columns]
    mask = np.empty((4, len(rows), len(columns)), bool)
    for a in range(2):
        for b in range(2):
            dx = left[:, a, 0, None] - right[None, :, b, 0]
            dy = left[:, a, 1, None] - right[None, :, b, 1]
            mask[2*a+b] = dx*dx + dy*dy >= reach*reach
    return mask if mask.any() else False


def smooth_numpy(k, x, y, weights, phi, no, ns, far):
    """Direct radial Hessian, including the two normal projections.

    Used with older libraries and when no native table is available. Bound
    intermediates to a strip of at most 4096 active pairs.
    """
    from scipy.special import hankel2
    out = np.zeros((4, len(x), len(y)), complex)
    i, j = np.nonzero(far)
    for start in range(0, len(i), 4096):
        r, s = i[start:start+4096], j[start:start+4096]
        obs, src = no[r], ns[s]
        dot = np.sum(obs*src, axis=1)
        accum = np.zeros((4, len(r)), complex)
        for a, wa in enumerate(weights):
            for b, wb in enumerate(weights):
                d = x[r, a] - y[s, b]
                dist = np.hypot(d[:, 0], d[:, 1])
                ab = np.sum(d*obs, axis=1)*np.sum(d*src, axis=1)/dist**2
                G = .25j*hankel2(0, k*dist)
                grad = -.25j*k*hankel2(1, k*dist)
                value = (dot-2*ab)*grad/dist - ab*k*k*G
                shape = np.outer(phi[a], phi[b]).ravel()
                accum += (wa*wb*shape)[:, None]*value
        out[:, r, s] = accum
    return out
