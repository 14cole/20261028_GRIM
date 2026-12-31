"""Opaque impedance, resistive sheets and conducting junctions."""
from __future__ import annotations

import numpy as np
from scipy.sparse import hstack, vstack, csr_matrix

from .assembly import Operator, fluxes
from .materials import impedance, ETA0
from .symmetry import sectors, flux_sectors


def boundary_values(scene, ghz):
    key = 'sheet' if scene.kind in ('sheet','region') else 'impedance'
    data = []
    for block in scene.boundaries:
        z = impedance(block.get(key, 0.), ghz, scene.root)/ETA0
        if abs(z)>1.e4 or 0<abs(z)<1.e-6:
            raise ValueError("Extreme impedance. Use an explicit PEC or a resolved material region")
        data.append(z)
    return np.array(data, complex)


def wave_factor(values, sheet):
    """Wavenumber ratio of weakly damped bound plane waves."""
    ratio = 1.
    for z in values:
        if not z:
            continue
        for kappa in (-1j*z*(2 if sheet else 1), -1j/z/(2 if sheet else 1)):
            if kappa.real<=0:
                continue
            beta = np.sqrt(1+kappa*kappa)
            if abs(beta.imag)<.35*abs(beta.real):
                ratio = max(ratio, float(abs(beta.real)))
    if ratio>6:
        raise ValueError(f"Bound surface wave needs {ratio:.2f} times the air resolution. Impedance out of range")
    return ratio


def opaque_maps(j, z):
    """J is continuous across the coating rim. M cannot flow onto a PEC face."""
    coated = np.repeat(z!=0, 3)
    required = np.asarray(abs(j).sum(0)).ravel()
    count = np.asarray(abs(j[coated]).sum(0)).ravel()
    indices = np.flatnonzero((required==count)&(count>0))
    if not len(indices):
        raise ValueError("Coating has no interior edge. Refine the coating patch")
    n, m = j.shape[1], len(indices)
    ej = hstack([j, csr_matrix((j.shape[0], m))], format='csr')
    mm = hstack([csr_matrix((j.shape[0], n)), j[:, indices]], format='csr')
    return ej, mm, indices


def surface_system(m, sym, k, kind, values, share, high, damping=.25):
    j, edges = fluxes(m)
    z = values[m.block]
    if kind=='sheet':
        op = Operator(m, j, k, high=high, sheet=z)
        return op, j, None, flux_sectors(m, sym, [(j,False)])
    if np.any(z):
        ej, mm, indices = opaque_maps(j, z)
        parts = sectors(m, sym, j, edges, indices)
        both = vstack([ej, mm], format='csr')
        op = Operator(m, both, k, high=high, both=True, sheet=z, damping=damping)
        return op, ej, mm, parts
    return Operator(m, j, k, share=share, high=high), j, None, sectors(m, sym, j, edges)
