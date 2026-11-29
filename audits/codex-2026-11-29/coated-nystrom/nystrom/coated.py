"""Experimental direct-trace Nyström solver for a closed PEC core in one material.

The CCW contour normals point out of the regions geometrically enclosed by
each respective loop. exp(+i omega t), outgoing H2, lengths in metres.
"""
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from numpy.polynomial.legendre import leggauss, legvander
from scipy.linalg import lu_factor, lu_solve
from scipy.linalg.lapack import zgecon
from scipy.special import hankel2

C0 = 299792458.0


@dataclass
class Mesh:
    starts: np.ndarray
    ends: np.ndarray
    lengths: np.ndarray
    panel_normal: np.ndarray
    z: np.ndarray
    weights: np.ndarray
    normal: np.ndarray
    t: np.ndarray
    owner: np.ndarray
    order: int
    inv_vander: np.ndarray


def _pair(parameter):
    if np.ndim(parameter) == 0:
        return (int(parameter), int(parameter))
    a, b = parameter
    return int(a), int(b)


def _gauss(order):
    x, w = leggauss(order)
    return (x + 1) / 2, w / 2


def make_mesh(vertices, order, depth):
    vertices = np.asarray(vertices, float)
    if vertices.ndim != 2 or vertices.shape[1] != 2 or len(vertices) < 3:
        raise ValueError("Expected at least three distinct loop vertices in metres.")
    if not np.isfinite(vertices).all() or order < 2 or depth < 0:
        raise ValueError("Invalid coordinates, polynomial order or refinement level.")
    end_vertices = np.roll(vertices, -1, axis=0)
    cross = vertices[:, 0] * end_vertices[:, 1] - vertices[:, 1] * end_vertices[:, 0]
    if np.sum(cross) <= 0:
        raise ValueError("Loops must be CCW and omit their repeated closing vertex.")
    splits = 2.0**(-np.arange(1, depth + 1))
    breaks = np.unique(np.r_[0, splits, 1 - splits, 1])
    coords = vertices[:, None, :] + (end_vertices - vertices)[:, None, :] * breaks[None, :, None]
    starts, ends = coords[:, :-1].reshape(-1, 2), coords[:, 1:].reshape(-1, 2)
    delta = ends - starts
    lengths = np.linalg.norm(delta, axis=1)
    if np.any(lengths == 0):
        raise ValueError("A zero-length panel is invalid.")
    panel_normal = np.column_stack((delta[:, 1], -delta[:, 0])) / lengths[:, None]
    t, w = _gauss(order)
    z = (starts[:, None, :] + t[:, None] * delta[:, None, :]).reshape(-1, 2)
    owner = np.repeat(np.arange(len(starts)), order)
    return Mesh(starts, ends, lengths, panel_normal, z, (lengths[:, None]*w).ravel(),
                panel_normal[owner], t, owner, order, np.linalg.inv(legvander(2*t-1, order-1)))


def layers(source, targets, k, near_order, same_owner=None, same_t=None):
    """Quadrature matrices S,D. D is principal value on its own contour."""
    u, wu = _gauss(near_order)
    p = source.order
    S = np.empty((len(targets), len(source.z)), complex)
    D = np.empty_like(S)
    delta = source.ends - source.starts
    for i, (a, length, normal) in enumerate(zip(source.starts, source.lengths, source.panel_normal)):
        cols = slice(p*i, p*(i+1))
        pos = targets - a
        t = (pos @ delta[i])/length**2
        signed = pos @ normal
        if same_owner is not None:
            own = same_owner == i
            signed[own] = 0.0
            t[own] = same_t[own]
        closest = t.clip(0, 1)
        distance = np.hypot(length*(t - closest), signed)
        far = distance > 0.9*length
        if far.any():
            r = np.hypot(length*(t[far, None] - source.t), signed[far, None])
            S[far, cols] = (-0.25j*hankel2(0, k*r)) * source.weights[cols]
            D[far, cols] = (-0.25j*k*hankel2(1, k*r)*signed[far, None]/r) * source.weights[cols]
        close = ~far
        if not close.any():
            continue
        # Split around the closest point, including endpoints of nearby panels.
        # The u^4 map integrates the same-panel weak logarithm without an
        # evaluation at the target. The straight-panel D principal value is zero.
        centre = closest[close, None]
        offsets = np.concatenate((-centre*u**4, (1-centre)*u**4), axis=1)
        weights = length*np.concatenate((centre*(4*u**3*wu), (1-centre)*(4*u**3*wu)), axis=1)
        r = np.hypot(length*((t[close,None]-centre) - offsets), signed[close,None])
        r[weights == 0] = 1.0
        eval_t = (centre + offsets).ravel()
        basis = (legvander(2*eval_t - 1, p-1) @ source.inv_vander).reshape((*r.shape, p))
        sw = -0.25j * hankel2(0, k*r) * weights
        dw = -0.25j*k * hankel2(1, k*r) * (signed[close,None]/r) * weights
        S[close, cols] = np.einsum('ij,ijp->ip', sw, basis)
        D[close, cols] = np.einsum('ij,ijp->ip', dw, basis)
    return S, D


def _targets(mesh, heldout):
    if not heldout:
        return mesh.z, mesh.owner, np.tile(mesh.t, len(mesh.starts)), np.eye(len(mesh.z))
    # One shifted test point per source node per straight panel, avoiding all
    # interpolation nodes. Include the actual interpolated trace in the jump.
    t = (np.arange(mesh.order) + 0.39) / mesh.order
    z = (mesh.starts[:,None,:] + t[:,None]*(mesh.ends-mesh.starts)[:,None,:]).reshape(-1,2)
    interpolate = legvander(2*t-1, mesh.order-1) @ mesh.inv_vander
    return z, mesh.owner, np.tile(t, len(mesh.starts)), np.kron(np.eye(len(mesh.starts)), interpolate)


def _operators(outer, core, k0, k1, near_order, heldout):
    xo, oo, to, Io = _targets(outer, heldout)
    xc, oc, tc, Ic = _targets(core, heldout)
    S0, D0 = layers(outer, xo, k0, near_order, oo, to)
    S1oo, D1oo = layers(outer, xo, k1, near_order, oo, to)
    S1co, D1co = layers(outer, xc, k1, near_order)
    S1oc, D1oc = layers(core, xo, k1, near_order)
    S1cc, D1cc = layers(core, xc, k1, near_order, oc, tc)
    return (0.5*Io-D0, k0*S0, 0.5*Io+D1oo, -k0*S1oo,
            D1co, -k0*S1co, k0*S1oc, -D1oc, k0*S1cc, 0.5*Ic-D1cc), xo


def _system(blocks, pol, beta):
    ext_u, ext_q, shell_u, shell_q, core_u, core_q, oc_q, oc_u, cc_q, cc_u = blocks
    n, m = len(ext_u), len(core_u)
    A = np.empty((2*n+m, 2*n+m), complex)
    A[:n, :n], A[:n, n:2*n], A[:n, 2*n:] = ext_u, ext_q, 0
    A[n:2*n, :n], A[n:2*n, n:2*n] = shell_u, beta*shell_q
    A[2*n:, :n], A[2*n:, n:2*n] = core_u, beta*core_q
    A[n:2*n, 2*n:] = oc_q if pol == 'TM' else oc_u
    A[2*n:, 2*n:] = cc_q if pol == 'TM' else cc_u
    return A


def solve(outer, core, freq_ghz, eps_r, mu_r, angles_deg, *, order=4, depth=0,
          near_order=24, batch_size=128, heldout=False, return_traces=False):
    """Return both monostatic bare amplitudes, diagnostics, timings and mesh metadata.

    order,depth may be integers or (outer,core) pairs. Unknown normal derivatives
    are scaled by k0 internally. All returned traces and normals are physical.
    The exterior incident plane wave is exp(+i k x.d). Held-out checks evaluate
    the original three boundary integral equations between the collocation nodes.
    """
    st = perf_counter()
    eps_r, mu_r = complex(eps_r), complex(mu_r)
    if any(v.real <= 0 or v.imag > 0 or not np.isfinite(v) for v in (eps_r, mu_r)):
        raise ValueError("Prototype supports passive material with positive real epsilon and mu.")
    if not np.isfinite(freq_ghz) or freq_ghz <= 0 or batch_size < 1 or near_order < 4:
        raise ValueError("Invalid positive frequency, batch size or quadrature order.")
    angles = np.asarray(angles_deg, float)
    if angles.ndim != 1 or not len(angles) or not np.isfinite(angles).all():
        raise ValueError("Expected a finite sequence of angles.")
    orders, depths = _pair(order), _pair(depth)
    o = make_mesh(outer, orders[0], depths[0])
    c = make_mesh(core, orders[1], depths[1])
    n, m = len(o.z), len(c.z)
    k0 = 2*np.pi*freq_ghz*1e9/C0
    k1 = k0*np.sqrt(eps_r*mu_r)
    blocks, _ = _operators(o, c, k0, k1, near_order, False)
    timings = {'assembly_s': perf_counter()-st}
    hblocks, hx = None, None
    if heldout:
        before = perf_counter()
        hblocks, hx = _operators(o, c, k0, k1, near_order, True)
        timings['heldout_assembly_s'] = perf_counter() - before
    directions = np.array([np.cos(np.deg2rad(angles)), np.sin(np.deg2rad(angles))])
    result = dict(fields={}, diagnostics={}, timings=timings, meshes={'outer':o, 'core':c})
    if return_traces:
        result['trace_data'] = {}
    for pol,beta in [('TM',mu_r),('TE',eps_r)]:
        before = perf_counter()
        A = _system(blocks, pol, beta)
        HA = _system(hblocks, pol, beta) if heldout else None
        fac = lu_factor(A)
        rcond, info = zgecon(fac[0], np.linalg.norm(A, 1))
        if info != 0 or rcond <= 0:
            raise np.linalg.LinAlgError("Singular trace system or invalid reciprocal condition estimate.")
        timings[pol+'_factor_s'] = perf_counter()-before
        before = perf_counter()
        bare = np.empty(len(angles), complex)
        trace_data = {}
        if return_traces:
            for key,size in [('u_outer',n),('dn_outer',n),('u_core',m),('dn_core',m)]:
                trace_data[key] = np.zeros((size,len(angles)), complex)
        residual = 0.
        heldout_error = np.zeros(3)
        for j in range(0,len(angles),batch_size):
            sl = slice(j,min(j+batch_size,len(angles)))
            d = directions[:,sl]
            inc = np.exp(1j*k0*o.z@d)
            b = np.zeros((len(A),len(d.T)),complex)
            b[:n] = inc
            x = lu_solve(fac,b)
            residual = max(residual,float(np.max(np.linalg.norm(A@x-b,axis=0)/np.linalg.norm(b,axis=0))))
            u, q = x[:n], k0*x[n:2*n]
            bare[sl] = np.sum(o.weights[:,None]*inc*(q - 1j*k0*(o.normal@d)*u),axis=0)
            if return_traces:
                trace_data['u_outer'][:, sl] = u
                trace_data['dn_outer'][:, sl] = q
                trace_data['dn_core' if pol=='TM' else 'u_core'][:, sl] = x[2*n:] * (k0 if pol=='TM' else 1)
            if heldout:
                diff = HA@x
                diff[:n] -= np.exp(1j*k0*hx@d)
                for idx,group in enumerate((diff[:n],diff[n:2*n],diff[2*n:])):
                    heldout_error[idx] = max(heldout_error[idx], np.max(abs(group)))
        result['fields'][pol] = bare
        diag = dict(condition_estimate=float(1/rcond), max_relative_residual=residual, system_size=len(A),
                    outer_nodes=n, core_nodes=m)
        if heldout:
            diag['max_heldout_abs_residual_by_equation'] = dict(zip(
                ('air_outer','shell_outer','shell_core'), map(float,heldout_error)))
        if return_traces:
            result['trace_data'][pol] = trace_data
        result['diagnostics'][pol] = diag
        timings[pol+'_solve_project_check_s'] = perf_counter()-before
    timings['total_s'] = perf_counter()-st
    return result
