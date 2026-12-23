"""Illumination and receive functionals of every oracle, for goal-oriented truncation weights.

forms(oracle, angles) -> (b, g, groups): RHS columns, the functional with
field = sum_j g[j, m] x[j, m] (up to one common constant), and a DOF group id
(density type) used to smooth the amplitudes.
"""
import numpy as np


def forms(oracle, angles):
    from ghost_backend.twod.assembly.kernels import incident_loads
    import ghost_backend.twod.solver as rcs
    mesh = oracle.mesh
    angles = np.asarray(angles, float)
    kind = getattr(oracle, 'kind', None)
    if kind is None:
        import ghost_backend.twod.formulations.regions as mr
        from ghost_backend.twod.formulations.combined_regions import exterior_double_density
        layout = oracle.layout
        k0 = next(p['k'] for p in layout['region_props'].values() if p.get('has_incident'))
        k0 = float(np.real(k0))
        b = mr.rhs_many(mesh, layout, k0, angles)
        mask, density = mr.exterior_projection(mesh, layout)
        double = exterior_double_density(mesh, layout)
        bu, bdn = incident_loads(mesh, k0, angles, element_mask=mask)
        g = transpose(density, layout['n_dof'], bu)
        if double is not None:
            g += transpose(double, layout['n_dof'], bdn)
        groups = np.zeros(layout['n_dof'], int)
        for index, (offset, count) in enumerate(layout['dof_map'].values()):
            groups[offset:offset+count] = index
        return b, g, groups
    k0, nn = oracle.k0, oracle.nn
    bu, bdn = incident_loads(mesh, k0, angles)
    bu, bdn = np.array(bu), np.array(bdn)
    if kind == 'dielectric':
        return (np.vstack([-bu, bdn]), np.vstack([bdn + 1j*k0*bu, np.zeros_like(bu)]), np.repeat([0, 1], nn))
    if kind == 'robin':
        b = np.array(rcs._robin_bie_rhs_many(mesh, oracle.alpha, oracle.pec_nodes, oracle.pol, k0, angles))
        return b, bu, np.asarray(oracle.pec_nodes, int)
    if kind == 'sheet_dielectric':
        layout = oracle.mixed
        b = np.array(layout.rhs(mesh, k0, angles))
        g = np.zeros_like(b)
        g[:nn] = layout.d[:, None]*bdn + (layout.s*layout.col_scale[:nn])[:, None]*bu
        groups = np.zeros(len(b), int); groups[nn:] = 1
        return b, g, groups
    if kind == 'sheet' and oracle.combination is None:
        from ghost_backend.twod.formulations.sheet import rhs_many
        b = np.array(rhs_many(mesh, k0, angles, oracle.pol, oracle.endpoints))
        return b, (bu if oracle.pol == 'TM' else bdn), np.zeros(nn, int)
    raise NotImplementedError(kind)


def transpose(density, n, loads, width=256):
    """density^T @ loads for the sparse linear map ``density`` (DOFs -> nodes)."""
    out = np.zeros((n, loads.shape[1]), complex)
    for start in range(0, n, width):
        stop = min(n, start+width)
        unit = np.zeros((n, stop-start), complex)
        unit[np.arange(start, stop), np.arange(stop-start)] = 1.
        out[start:stop] = density(unit).T @ loads
    return out
