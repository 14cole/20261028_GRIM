"""Radial waves in a round body of concentric layers, for the exact series of cylinders and spheres.

A wave is known by its value u and its flux w*du/dr at a radius. Both are continuous where two media meet: w is 1/mu for the
axial electric field and 1/eps for the axial magnetic field of a cylinder, and 1/eps (TM) and 1/mu (TE) for a sphere's Debye
potentials. Only the ratio of the two counts, so they are scaled freely.

In every medium the wave is a sum of J and H2, both scaled by their exponential. J and Y, the usual pair, become the same
growing wave in an absorbing layer: their difference, which holds what comes back from the core, is then lost.
"""
import numpy as np
from scipy import special as sp

TINY = 1e-280       # J keeps its digits above this


def wave_number(k0, eps, mu):
    """The root that decays outwards for exp(+j*omega*t); the fields do not depend on this choice."""
    k = k0*np.sqrt(complex(eps)*complex(mu))
    return -k if k.imag > 0 else k


def orders(highest, k0, radius, offset=0.):
    """0..highest plus ``offset``, as far as air's coefficients exceed 1e-300: higher ones do not count, even at a resonance."""
    order = np.arange(highest+1)+offset
    return order[abs(sp.hankel2(order, k0*radius)) < 1e150]


def _waves(order, k, radius, spherical):
    """J and H2 with their slopes over r, without the factors exp(|Im z|) and exp(-jz)."""
    z, found = k*radius, []
    for function in (sp.jve, sp.hankel2e):
        u = function(order, z)
        slope = k*(function(order-1, z)-order/z*u)
        if spherical:       # z*j_n(z) and z*h_n(z), up to a constant
            slope = slope+u/(2*radius)
        found += [u, slope]
    return found


def _scaled(value, flux):
    size = np.maximum(abs(value), abs(flux))
    return value/size, flux/size


def _growth(order, z):
    """z*J'/J by a continued fraction, for orders so far above |z| that J itself is too small for a number."""
    ratio = 0.
    for i in range(60, 0, -1):
        ratio = z/(2*(order+i)-z*ratio)
    return order-z*ratio


def inside(order, k, weight, radius, spherical=False):
    """Value and flux at the surface of a solid core."""
    with np.errstate(all='ignore'):
        u, slope = _waves(order, k, radius, spherical)[:2]
        tiny = abs(u) < TINY
        return _scaled(np.where(tiny, 1, u), weight*np.where(tiny, (_growth(order, k*radius)+spherical/2)/radius, slope))


def across(order, value, flux, k, weight, inner, outer, spherical=False):
    """Value and flux at the outer radius of a layer from those at its inner radius."""
    with np.errstate(all='ignore'):
        j, dj, h, dh = _waves(order, k, inner, spherical)
        J, dJ, H, dH = _waves(order, k, outer, spherical)
        regular = value*dh-flux/weight*h
        outgoing = (flux/weight*j-value*dj)*np.exp(-1j*k*(outer-inner)+abs(k.imag)*(inner-outer))
        u, du = regular*J+outgoing*H, weight*(regular*dJ+outgoing*dH)
        # Where the order is far above k*r, J loses its digits and H2 overflows. Nothing passes the layer then, unless it is
        # very thin.
        lost = ~(np.isfinite(u) & np.isfinite(du)) | (abs(j) < TINY) | (abs(J) < TINY)
        if np.any(lost & ((inner/outer)**(2*abs(order)) > 1e-16)):
            raise ValueError('The series cannot be computed for so thin a layer with so small a wave number.')
        if np.any(lost):
            core = inside(order, k, weight, outer, spherical)
            u, du = np.where(lost, core[0], u), np.where(lost, core[1], du)
        return _scaled(u, du)


def reflected(order, value, flux, k0, radius, spherical=False):
    """Coefficients of the outgoing waves in air for an incident J of size one."""
    j, dj, h, dh = _waves(order, k0, radius, spherical)
    return -(j*flux-dj*value)/(h*flux-dh*value)*np.exp(1j*k0*radius)
