"""Opaque impedance, resistive sheets and conducting junctions."""
from __future__ import annotations

import numpy as np
from scipy.sparse import hstack, vstack, csr_matrix, coo_matrix

from .assembly import Operator, fluxes
from .materials import impedance, ETA0
from .symmetry import sectors, flux_sectors


def boundary_values(scene, ghz):
    data = []
    for block in scene.boundaries:
        key = 'sheet' if 'sheet' in block else 'impedance'
        z = impedance(block.get(key, 0.), ghz, scene.root)/ETA0
        if abs(z)>1.e4 or 0<abs(z)<1.e-6:
            raise ValueError("Extreme impedance. Use an explicit PEC or a resolved material region")
        data.append(z)
    return np.array(data, complex)


def sheet_scale(scene):
    """Convert Z/eta0 to Z/eta_host only for dispersion and matching checks."""
    factor = np.ones(len(scene.boundaries),complex)
    if scene.kind=='region':
        for i,s in enumerate(scene.boundaries):
            if ('sheet' in s and s['minus']==s['plus']) or 'impedance' in s:
                eps,mu = scene.materials[s['plus']]
                factor[i] = np.sqrt(eps/mu)
    return factor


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
        raise ValueError(f"Bound surface wave needs {ratio:.2f} times the host resolution. Impedance out of range")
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
    if np.any((z!=0)&(np.diff(mm.indptr[::3])==0)):
        raise ValueError("An isolated coating triangle has no magnetic edge. Refine the coating patch")
    return ej, mm, indices


def orient_skin(mesh,sheet):
    """Restore the outward normal across contacts that split the closed skin."""
    from .topology import Mesh,orient
    body = ~sheet[mesh.block]
    if not np.any(body):
        return
    subset = Mesh(mesh.points,mesh.faces[body],mesh.block[body])
    orient(subset)
    if not np.array_equal(mesh.faces[body],subset.faces):
        mesh.faces = mesh.faces.copy()
        mesh.faces[body] = subset.faces
        mesh.notes.extend(subset.notes)


def skin_magnetic(mesh,z,free,*,stop_on_pec=True):
    """Build the skin fluxes without assuming any particular electric basis.

    Free sheets in air carry no magnetic jump. A conducting fin of
    zero sheet impedance also enforces zero tangential electric field
    along its contact. An attached finite resistance allows a common
    nonzero tangential field down the line.
    """
    from .topology import edge_index
    _,order,off = edge_index(mesh.faces)
    coated = ~free & (z!=0)
    skin = coated[order//3]
    count = np.add.reduceat(skin,off[:-1])
    if np.any(count>2):
        raise ValueError("More than two opaque panels meet at one edge")
    take = count==2
    if stop_on_pec:
        perfect = (free & (z==0))[order//3]
        take &= ~np.logical_or.reduceat(perfect,off[:-1])
    first = np.r_[0,np.cumsum(count[:-1])][take]
    pair = order[skin][first[:,None]+np.arange(2)]
    if not len(pair):
        raise ValueError("Impedance skin has no interior magnetic edge. Refine the coated region")
    rows = pair.ravel()
    cols = np.repeat(np.arange(len(pair)),2)
    m = coo_matrix((np.tile([1.,-1.],len(pair)),(rows,cols)),
                   shape=(mesh.faces.size,len(pair))).tocsr()
    if np.any(coated&(np.diff(m.indptr[::3])==0)):
        raise ValueError("An isolated coating triangle has no magnetic edge. Refine the coating patch")
    return m


def mixed_surface(mesh,sym,k,values,sheet,high,cancel,*,dual_wall=False):
    """One exterior, a closed impedance skin, and open electric sheets."""
    from .regions import RegionalOperator
    from .screens import loading
    free = sheet[mesh.block]
    z = values[mesh.block]
    skin = np.where(free,0.,z)
    if not np.any(skin):
        return surface_system(mesh,sym,k,'sheet',values,0.,high)
    j,_ = fluxes(mesh)
    m = skin_magnetic(mesh,z,free)
    ej = hstack([j,csr_matrix(m.shape)],format='csr')
    mm = hstack([csr_matrix(j.shape),m],format='csr')
    parts = flux_sectors(mesh,sym,[(ej,False),(mm,True)])
    op = Operator(mesh,vstack([ej,mm],format='csr'),k,high=high,both=True,sheet=skin,dual_wall=dual_wall)
    load = loading(mesh,np.where(sheet,values,0.),ej,None,cancel)
    return RegionalOperator([op],load),ej,mm,parts


def surface_system(m, sym, k, kind, values, share, high, damping=.25, *, dual_wall=False):
    j, edges = fluxes(m)
    z = values[m.block]
    if kind=='sheet':
        op = Operator(m, j, k, high=high, sheet=z)
        return op, j, None, flux_sectors(m, sym, [(j,False)])
    if np.any(z):
        ej, mm, indices = opaque_maps(j, z)
        parts = sectors(m, sym, j, edges, indices)
        both = vstack([ej, mm], format='csr')
        op = Operator(m, both, k, high=high, both=True, sheet=z, damping=damping, dual_wall=dual_wall)
        return op, ej, mm, parts
    return Operator(m, j, k, share=share, high=high), j, None, sectors(m, sym, j, edges)
