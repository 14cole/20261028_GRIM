"""Short recurrence for reciprocal electric and magnetic volume polarizations."""
from __future__ import annotations

import math

import numpy as np


def predicted_steps(waves, index):
    """Primary steps per polarization. See checks.iteration_budget."""
    phase = math.pi*waves*max(0.,index-1.)
    if phase>=math.sqrt(298./8):
        return 300
    return max(20,math.ceil(2.+8.*phase**2))


def plan(requested, hybrid, cells, normal_bytes, budget):
    """Choose the primary iteration and reserve memory for any retry."""
    small = requested=='compact' or (requested=='auto' and normal_bytes>budget)
    if small:
        # The base estimate includes 30 six-component Arnoldi vectors.
        # Keep room for GMRES(12), plus two local 3 by 3 tensors if
        # caching the response for a pure volume recurrence.
        saved = 16*cells*((30-12)*6-(0 if hybrid else 18))
        first = 'gmres' if hybrid else 'cocr'
        backup = None if hybrid else 'gmres'
    else:
        saved = 0
        first = 'gmres'
        backup = 'cocr' if requested=='auto' and not hybrid else None
    detail = dict(requested=requested,first=first,backup=backup,restart=12 if small else 30,
                  saved_bytes=saved,recurrence_products=0,recurrence_solved=0,
                  gmres_fallbacks=0,recurrence_fallbacks=0,reasons={})
    return detail,normal_bytes-saved


def _reaction(v,z):
    """vᵀ W z and a scale to detect a nearly isotropic vector in this form."""
    value = np.einsum('ij,ij->',v[:,:3],z[:,:3])
    if v.shape[1]==6:
        value -= np.einsum('ij,ij->',v[:,3:],z[:,3:])
    scale = np.linalg.norm(v)*np.linalg.norm(z)
    if not np.isfinite(value) or not np.isfinite(scale) or abs(value)<=1.e-13*scale:
        return None
    return value


def cocr(field,chi,response,conv,apply,norm,tolerance,steps,record):
    """Return polarization or a reason to retry from zero with GMRES.

    Let the free-space operator be K = s I + K'. H = (I - s χ)^-1 χ
    is the local response. The field system B = I - K' H is symmetric
    under the transpose form with weight W H for W = diag(I, -I).
    Track the field residual r and its polarization z = H r. The
    polarization residual of the original system is χ r. Always
    recompute it from scratch in the caller before using a solution.
    """
    def action(r,z):
        v = conv.apply(z)
        record['recurrence_products'] += 1
        v *= -1.
        v += conv.self_term*z
        v += r
        return v

    r = field.copy()
    x = np.zeros_like(r)
    if norm==0.:
        return x.ravel(),None
    z = apply(response,r)
    p = z.copy()
    v = action(r,z)
    rho = _reaction(v,z)
    best,stale = 1.,0
    for j in range(300):
        if rho is None:
            return None,'small residual reaction'
        w = apply(response,v)
        denom = _reaction(v,w)
        if denom is None:
            return None,'small direction reaction'
        alpha = rho/denom
        x += alpha*p
        r -= alpha*v
        rel = float(np.linalg.norm(apply(chi,r))/norm)
        steps.append(rel)
        if rel<=tolerance:
            return x.ravel(),None
        if not rel<1.e6:
            return None,'residual growth'
        if rel<best*.99:
            best,stale = rel,0
        else:
            stale += 1
            if stale>=60:
                return None,'stagnation'
        if j==299:
            break
        z -= alpha*w
        t = action(r,z)
        new = _reaction(t,z)
        if new is None:
            return None,'small residual reaction'
        beta = new/rho
        rho = new
        p *= beta
        p += z
        v *= beta
        v += t
    return None,'iteration limit'
