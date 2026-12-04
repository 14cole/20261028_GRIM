"""Two-density transmission system with a combined exterior potential.

The exterior scattered field is (D + eta*S) psi, eta = i*k0; the interior
field is S1*phi. W uses the code's minus-normal-derivative-of-D convention.
The imaginary coupling removes the fictitious interior Neumann nullspace
of the former pure exterior double-layer representation.
"""
import numpy as np
from ghost_backend.twod.assembly.mass import add_mass
from ghost_backend.twod.assembly.session import current_session, system_key


def coupling(k0):
    return 1j * complex(k0)


def assembly_resources(nnodes, obs_order=8, src_order=8):
    """Owned operator storage for the same rule decision used by assembly.

    Equal rules scatter all four exterior operators directly into the system.
    Unequal rules need one separate n-by-n single-layer operator; never infer
    its absence from the formulation name or polynomial degree alone.
    """
    fused = obs_order == src_order
    return dict(assembly_operator_entries=0 if fused else int(nnodes)**2,
                assembly_direct_destinations=bool(fused),
                assembly_observer_order=obs_order, assembly_source_order=src_order)


def assemble_system(mesh, infos, pol, k0, obs_order=8, src_order=8):
    import ghost_backend.twod.solver as rcs
    from ghost_backend.compressed.runtime import enabled, native
    if enabled():return native(mesh,infos,pol,k0,'dielectric',obs_order,src_order)[0]
    n = len(mesh.nodes)
    info = infos[0]
    numerator, denominator = ((info.mu_minus, info.mu_plus) if pol == 'TM'
                              else (info.eps_minus, info.eps_plus))
    factor = complex(numerator / denominator) if abs(denominator) > rcs.EPS else 1.0
    session = current_session()
    key = system_key(mesh, infos, 'dielectric', obs_order, src_order) if session is not None else None
    previous = session.take(key, pol) if session is not None else None
    if previous is not None:
        matrix, old_factor = previous
        if abs(old_factor) > rcs.EPS:
            matrix[n:, n:] *= factor / old_factor
            return matrix
        previous = matrix = None
    k1_vals = {complex(i.k_plus) for i in infos if i.plus_region > 0}
    if not k1_vals:
        k1_vals = {complex(i.k_minus) for i in infos if i.minus_region > 0}
    if not k1_vals:
        raise ValueError('Dielectric indirect solver requires a dielectric region.')
    k1 = k1_vals.pop()
    from ghost_backend.execution.dense_memory import admit_retry_matrix
    admit_retry_matrix(2*n)
    matrix = np.zeros((2*n, 2*n), complex, order='F')
    eta = coupling(k0)
    fused = assembly_resources(n, obs_order, src_order)['assembly_direct_destinations']
    if fused:
        from ghost_backend.twod.assembly.scatter import SystemScatter
        ids = np.arange(n)
        def output(offset, weight):
            return SystemScatter(matrix, n, ids, ids,
                [(ids + offset, ids, np.full(n, weight, complex))])
        # One traversal shares the exterior Green moments for S, K', D and W.
        # The common assembler retains W's independently qualified far rule.
        rcs._assemble_linear_operator_matrices_multi(mesh, k0, True, [None],
            obs_order=obs_order, src_order=src_order, output_node_ids_many=[(ids, ids)],
            operator_outputs=[(output(0, eta), output(n, -eta))],
            additional_operator_outputs=[(output(0, 1), output(n, 1))])
    else:
        # Unequal observer/source rules do not have the same discrete transpose.
        s, k = rcs._assemble_linear_operator_matrices(mesh, k0, False,
            obs_order=obs_order, src_order=src_order,
            double_layer_destination=matrix[:n, :n])
        s *= eta
        matrix[:n, :n] += s
        s = k = None
        rcs._assemble_linear_operator_matrices(mesh,k0,True,
            obs_order=obs_order,src_order=src_order,compute_single_layer=False,
            double_layer_destination=matrix[n:,:n])
        matrix[n:,:n] *= -eta
    add_mass(matrix[n:, :n], mesh, .5 * eta)
    add_mass(matrix[:n, :n], mesh, .5)
    s, k = rcs._assemble_linear_operator_matrices(mesh, k1, True,
        obs_order=obs_order, src_order=src_order,
        single_layer_destination=matrix[:n, n:], double_layer_destination=matrix[n:, n:])
    matrix[:n, n:] *= -1
    s = k = None
    add_mass(matrix[n:, n:], mesh, .5)
    matrix[n:, n:] *= factor
    if not fused:
        rcs._assemble_linear_hypersingular_matrix(mesh, k0, obs_order=obs_order,
            src_order=src_order, destination=matrix[n:, :n])
    if session is not None:
        session.save(key, pol, (matrix, factor))
    return matrix


def rhs_many(mesh, k0, angles, *, readonly=False):
    """Build [-u, dn]. The monostatic field solver can share its read-only RHS."""
    from ghost_backend.twod.assembly.kernels import freeze_dielectric_rhs, incident_loads
    n = len(mesh.nodes)
    rhs = np.zeros((2*n, len(angles)), complex)
    incident_loads(mesh, k0, angles, rhs[:n], rhs[n:], retain_projection=not readonly)
    rhs[:n] *= -1
    if readonly:
        freeze_dielectric_rhs(mesh, k0, angles, rhs)
    return rhs
