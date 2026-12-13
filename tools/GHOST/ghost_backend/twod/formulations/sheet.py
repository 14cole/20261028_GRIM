"""Shared sheet and sheet/PEC matrix assembly, including open-edge conditions.

Sheets keep their single-potential equations (TM: S current; TE: D jump with
the hypersingular W). On a sheet+PEC scene every closed, consistently oriented
TYPE 2 loop additionally carries a second potential on the same density, so
the conductor's fictitious interior resonances are removed:

* TM: u_s = S x + gamma*D x_pec, gamma = sigma/(i*k0) (as the regional
  combined potential), rows u = 0 on PEC and the sheet law on sheets;
* TE: u_s = D x + eta*S x_pec, eta = sigma*i*k0 (as the dielectric exterior),
  rows dn(u) = 0 on PEC and the sheet law on sheets.

sigma = +1 where the exterior lies on the panel's minus side. The sheet rows
receive the conductor's second potential through its (disjoint, regular)
kernels; no sheet may touch a conductor (rejected upstream). Open TYPE 2
strips and polynomial bases keep the single-potential equations;
the solver then reports that the conductor is not resonance-protected.
"""
import numpy as np
from ghost_backend.twod.assembly.mass import add_mass


def pec_combination(mesh, infos, pol=None):
    """Element signs of the closed conductor loops of a sheet+PEC scene, or None."""
    if not mesh.elements or any(len(e.node_ids) != 2 for e in mesh.elements):
        return None
    conductor = np.array([int(info.seg_type) != 1 for info in infos], bool)
    if not np.any(conductor) or np.all(conductor):
        return None
    sigma = np.zeros(len(infos))
    arrivals, departures = {}, {}
    for ei in np.flatnonzero(conductor):
        info, element = infos[ei], mesh.elements[ei]
        if (info.minus_region < 0) == (info.plus_region < 0):
            return None
        sigma[ei] = 1. if info.plus_region < 0 else -1.
        departures.setdefault(int(element.node_ids[0]), []).append(ei)
        arrivals.setdefault(int(element.node_ids[1]), []).append(ei)
    nodes = sorted(set(arrivals) | set(departures))
    node_sigma = np.zeros(len(mesh.nodes))
    for node in nodes:
        into, out = arrivals.get(node, []), departures.get(node, [])
        if len(into) != 1 or len(out) != 1 or sigma[into[0]] != sigma[out[0]]:
            return None
        node_sigma[node] = sigma[into[0]]
    return dict(mask=conductor, sigma=sigma, node_sigma=node_sigma, nodes=np.asarray(nodes, int))


def _combined_matrix(mesh, pol, k0, combination, obs_order, src_order):
    """Accumulate S + gamma D or W - eta K' in a single owned matrix.

    The P1 conductors are disjoint closed loops. Every incident element
    at a conductor node has the same sign, so filtering source columns
    is equivalent to applying the signed conductor element masks.
    """
    matrix = combined_kernels(mesh, pol, k0, combination, obs_order, src_order)
    # The trace and potential signs cancel on both loop orientations.
    add_mass(matrix, mesh, .5 * coupling_weight(pol, k0), combination['mask'].astype(float))
    return matrix


def coupling_weight(pol, k0):
    return 1 / (1j * k0) if pol == 'TM' else 1j * k0


def combined_kernels(mesh, pol, k0, combination, obs_order, src_order, *,
                     query=None, prepared_geometry=None):
    """Scatter the two potentials together, without mass terms or endpoint conditions.

    The dense solver owns the full destination. A compressed query owns only
    the requested rectangle. Keep global source signs even for permuted IDs.
    """
    import ghost_backend.twod.solver as rcs
    from ghost_backend.twod.assembly.scatter import MatrixDestination, SystemScatter

    n = len(mesh.nodes)
    empty = np.empty(0, dtype=np.int64)
    if query is None:
        rows = cols = row_map = col_map = np.arange(n, dtype=np.int64)
        matrix = np.zeros((n, n), complex, order='F')
        primary = MatrixDestination(matrix, n)
    else:
        rows, cols = query
        matrix = np.zeros((len(rows), len(cols)), complex)
        if not len(rows) or not len(cols):
            return matrix
        row_map = np.full(n, -1, np.int64)
        col_map = np.full(n, -1, np.int64)
        row_map[rows] = np.arange(len(rows))
        col_map[cols] = np.arange(len(cols))
        primary = SystemScatter(matrix, n, rows, cols, [(row_map, col_map, None)])
    unused = SystemScatter(matrix, n, empty, empty, [])
    tm = pol == 'TM'
    coupling = coupling_weight(pol, k0)
    routes = []
    for sign in (1., -1.):
        selected = combination['node_sigma'] == sign
        if np.any(selected[cols]):
            columns = np.where(selected, col_map, -1)
            weight = sign * (coupling if tm else -coupling)
            routes.append((row_map, columns, np.full(n, weight, complex)))
    conductors = cols[combination['node_sigma'][cols] != 0]
    secondary = SystemScatter(matrix, n, rows, conductors, routes)
    rcs._assemble_linear_operator_matrices_multi(
        mesh, k0, not tm, [None], obs_order=obs_order, src_order=src_order,
        compute_single_layer=tm, compute_double_layer=bool(routes),
        output_node_ids_many=[(rows, cols)], prepared_geometry=prepared_geometry,
        operator_outputs=[(primary if tm else unused, secondary)],
        additional_operator_outputs=None if tm else [(unused, primary)])
    return matrix


def field_options(mesh, infos, pol, k0, combination=None):
    """Second far-field potential of the combined conductor density, or {}."""
    combination = pec_combination(mesh, infos, pol) if combination is None else combination
    if combination is None:
        return {}
    weight = combination['node_sigma'] * coupling_weight(pol, float(k0))
    return dict(second_potential='DLP' if pol == 'TM' else 'SLP',
                second_density_builder=lambda solution: weight[:, None]*solution[:len(mesh.nodes)],
                second_element_mask=combination['mask'])


def assemble_system(mesh, infos, pol, k0, obs_order=8, src_order=8):
    import ghost_backend.twod.solver as rcs
    from ghost_backend.compressed.runtime import enabled, native
    endpoints = rcs._geometric_sheet_endpoint_nodes(mesh, infos) if pol == 'TE' else np.empty(0, dtype=int)
    if enabled():
        operator,oracle=native(mesh,infos,pol,k0,'sheet',obs_order,src_order)
        return operator,oracle.endpoints
    z = np.asarray([complex(i.robin_impedance) if int(i.seg_type) == 1 else 0.0 for i in infos])
    combination = pec_combination(mesh, infos, pol)
    if combination is not None:
        matrix = _combined_matrix(mesh, pol, k0, combination, obs_order, src_order)
    elif pol == 'TM':
        matrix, _ = rcs._assemble_linear_operator_matrices(mesh, k0, False,
            obs_order=obs_order, src_order=src_order, compute_double_layer=False)
    else:
        destination = np.zeros((len(mesh.nodes), len(mesh.nodes)), complex, order='F')
        matrix = rcs._assemble_linear_hypersingular_matrix(mesh, k0,
            obs_order=obs_order, src_order=src_order, destination=destination)
    coefficient = z / (1j * k0 * rcs.ETA0) if pol == 'TM' else (1j * k0 / rcs.ETA0) * z
    if np.any(coefficient != 0):
        add_mass(matrix, mesh, -1., coefficient)
    if endpoints.size:
        matrix[endpoints] = 0
        matrix[endpoints, endpoints] = 1
    return matrix, endpoints


def rhs_many(mesh, k0, angles, pol, endpoints):
    from ghost_backend.twod.assembly.kernels import incident_loads
    bu, bdn = incident_loads(mesh, k0, angles, want_u=pol == 'TM', want_dn=pol == 'TE')
    rhs = -bu if pol == 'TM' else bdn
    if endpoints.size:
        rhs[endpoints] = 0
    return rhs
