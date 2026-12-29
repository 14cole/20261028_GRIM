"""First-order isotropic thin-layer transmission model, including normal terms."""

import math
from ghost_backend.execution.runtime import dataclass, replace
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

from ghost_backend.execution.metrics import timed_stage


@dataclass(frozen=True)
class ThinLayerDefinition:
    thickness_m: float
    dielectric_flag: int

    @classmethod
    def from_row(cls, row, *, meters_scale=1.0):
        if len(row) != 4 or str(row[1]).lower() != "thin_dielectric":
            raise ValueError("Thin layer requires: flag thin_dielectric thickness dielectric_flag")
        thickness = float(row[2])
        material = float(row[3])
        thickness_m = thickness * meters_scale
        if not (thickness > 0 and math.isfinite(thickness_m) and thickness_m > 0):
            raise ValueError("Thin-layer thickness must be positive and finite in the selected geometry units.")
        if not math.isfinite(material) or material <= 0 or not material.is_integer():
            raise ValueError("Thin-layer dielectric flag must be a positive integer.")
        return cls(thickness_m, int(material))


def layer_for_mesh(mesh, materials, frequency_ghz):
    models = [materials.impedance_models.get(int(element.ibc_flag)) for element in mesh.elements]
    if not models or not all(isinstance(model, ThinLayerDefinition) for model in models):
        raise ValueError("Thin dielectric layers currently require an all-layer geometry; coupling to other boundary models is not implemented.")
    if len(set(models)) != 1:
        raise ValueError("All thin-layer segments must currently have the same thickness and dielectric material.")
    model = models[0]
    eps, mu = materials.get_medium(model.dielectric_flag, frequency_ghz)
    return eps, mu, model.thickness_m


def validate_thin_layer(epsilon, permeability, thickness_m, k0):
    from ghost_backend.twod.solver import _validate_passive_medium
    eps, mu = _validate_passive_medium(epsilon, permeability, "Thin dielectric layer")
    d, k = float(thickness_m), float(k0)
    if not math.isfinite(d) or d <= 0 or not math.isfinite(k) or k <= 0:
        raise ValueError("Thin-layer thickness and wavenumber must be positive and finite.")
    electrical_thickness = k * d * max(1.0, abs(complex(eps * mu) ** 0.5))
    if electrical_thickness > 0.15:
        raise ValueError(
            f"Thin-layer electrical thickness {electrical_thickness:.4g} exceeds "
            "k*d*max(1,|sqrt(epsilon*mu)|) <= 0.15. Use explicit bulk geometry."
        )
    return eps, mu, d, electrical_thickness


def _continuous_oriented_mesh(mesh):
    """Join geometric nodes and orient each nonbranching midsurface consistently.

    The general interface mesh splits traces by segment/material region. A
    homogeneous collapsed layer instead has one continuous trace at a shared
    geometric node, regardless of segment names or authoring direction. Work
    on copies so other formulations and cached geometry remain unchanged.
    """
    from ghost_backend.twod.geometry import LinearMesh, ThinLayerMidsurface
    if any(len(element.node_ids) != 2 for element in mesh.elements):
        raise ValueError("The collapsed thin dielectric layer model requires a linear basis. Select P1.")
    if isinstance(mesh, ThinLayerMidsurface):
        return mesh
    nodes_by_key = {}
    incident = {}
    ends = []
    for index, element in enumerate(mesh.elements):
        keys = tuple(mesh.nodes[node].key for node in element.node_ids)
        if keys[0] == keys[1]:
            raise ValueError("Thin-layer element collapses to one geometric node.")
        ends.append(keys)
        for key, node in zip(keys, element.node_ids):
            nodes_by_key.setdefault(key, mesh.nodes[node])
            incident.setdefault(key, []).append(index)
    if any(len(edges) > 2 for edges in incident.values()):
        raise ValueError("Thin-layer branching junctions require explicit bulk geometry.")
    keys = sorted(nodes_by_key)
    node_ids = {key: index for index, key in enumerate(keys)}
    pending = set(range(len(mesh.elements)))
    elements = []
    source_indices = []

    starts = sorted(key for key in keys if len(incident[key]) == 1) + keys
    for current in starts:
        while True:
            available = [edge for edge in incident[current] if edge in pending]
            if not available:
                break
            edge = min(available, key=lambda i: ends[i][1] if ends[i][0] == current else ends[i][0])
            pending.remove(edge)
            a, b = ends[edge]
            original = mesh.elements[edge]
            reverse = a != current
            following = a if reverse else b
            changes = {"node_ids": (node_ids[current], node_ids[following])}
            if reverse:
                changes.update(p0=original.p1, p1=original.p0,
                               tangent=-original.tangent, normal=-original.normal)
            elements.append(replace(original, **changes))
            source_indices.append(edge)
            current = following
    physical = LinearMesh(nodes=[nodes_by_key[key] for key in keys], elements=elements)
    curvature, maximum_turn = _midsurface_geometry(physical)
    return ThinLayerMidsurface(physical.nodes, physical.elements, source_indices, curvature, maximum_turn)


def _midsurface_geometry(mesh):
    """Qualify the fixed polygonal midsurface, independent of panel subdivision.

    Straight runs represent geometry, whereas the panels within each run only
    resolve the unknown fields. Joining roundoff-collinear neighbors recovers
    those runs even when a line was authored as several primitives/segments or
    subdivided unevenly by the mesher. No segment names or mesh provenance are
    needed, so the direct mesh API uses the same qualification.

    A finely faceted curve is an approximation to a smooth midsurface, not an
    exactly smooth polygon. Use the existing faceting/hp corner convention to
    exclude clearly sharp turns; the implied radius does not certify the
    physical approximation or infer a rounding radius at a real corner.
    """
    from ghost_backend.twod.geometry import FACET_ADVISORY_MAX_TURN_DEG

    at_node = {}
    parents = list(range(len(mesh.elements)))
    for index, element in enumerate(mesh.elements):
        for node in element.node_ids:
            at_node.setdefault(node, []).append(index)

    def root(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    turns = []
    for connected in at_node.values():
        if len(connected) > 2:
            raise ValueError("Thin-layer branching junctions require explicit bulk geometry.")
        if len(connected) != 2:
            continue
        ia, ib = connected
        a, b = mesh.elements[ia], mesh.elements[ib]
        cross = float(a.tangent[0] * b.tangent[1] - a.tangent[1] * b.tangent[0])
        dot = float(np.dot(a.tangent, b.tangent))
        turn = math.atan2(abs(cross), dot)
        coordinate_scale = max(float(np.max(np.abs(a.p0))), float(np.max(np.abs(a.p1))),
                               float(np.max(np.abs(b.p0))), float(np.max(np.abs(b.p1))))
        # Interpolation of a straight primitive can change its unit tangent in
        # the last bits. Bound the roundoff allowance so it cannot erase a
        # geometrically meaningful turn on poorly translated tiny geometry.
        roundoff = min(1.0e-7, 32 * np.finfo(float).eps *
                       (1 + coordinate_scale / min(a.length, b.length)))
        if turn <= roundoff:
            parents[root(ia)] = root(ib)
        else:
            turns.append((ia, ib, turn))

    lengths = np.zeros(len(mesh.elements))
    for index, element in enumerate(mesh.elements):
        lengths[root(index)] += element.length
    maximum_turn = max((turn for _, _, turn in turns), default=0.0)
    if maximum_turn > math.radians(FACET_ADVISORY_MAX_TURN_DEG) + 1.0e-12:
        raise ValueError(
            f"Thin-layer midsurface has a sharp/coarsely faceted turn "
            f"({math.degrees(maximum_turn):.4g} degrees; supported smooth-curve "
            f"faceting is at most {FACET_ADVISORY_MAX_TURN_DEG:g} degrees). "
            "Use explicit bulk geometry for sharp corners; draw a curved "
            "midsurface more finely if it represents a smooth surface."
        )
    max_curvature = max((turn / (0.5 * (lengths[root(ia)] + lengths[root(ib)]))
                         for ia, ib, turn in turns), default=0.0)
    return max_curvature, math.degrees(maximum_turn)


def _thickness_curvature_ratio(mesh, thickness):
    ratio = thickness * mesh.max_curvature
    if ratio > 0.05:
        raise ValueError("Thin-layer thickness/curvature radius exceeds 0.05; use explicit bulk geometry.")
    return ratio


def _prepare_formulation_mesh(mesh, interface_infos, materials, frequency_ghz):
    """Use the physical midsurface and its aligned per-channel information for thin layers.

    Input infos are in the original interface mesh's element order. A planner
    can reuse the physical mesh with the other channel's original infos.
    """
    if not any(info.bc_kind == 'thin_layer' for info in interface_infos):
        return mesh, interface_infos, None
    from ghost_backend.twod.constants import C0
    layer = layer_for_mesh(mesh, materials, frequency_ghz)
    validate_thin_layer(*layer, 2 * math.pi * frequency_ghz * 1e9 / C0)
    mesh = _continuous_oriented_mesh(mesh)
    _thickness_curvature_ratio(mesh, layer[2])
    return mesh, [interface_infos[i] for i in mesh.source_element_indices], layer


def jump_bounds(beta):
    """Weights of d^2/12 times the stiffness matrix that bound the flux jump and the field jump.

    At the spatial frequency s along a layer the flux jump grows like d (1-1/beta) s^2 and the
    field jump like d (beta-1). With the fields of the layer itself the first one resonates at
    s = 2/(d (1-1/beta)) for beta > 1 and the second at s = 2/(d (1-beta)) for beta < 1. A slab
    has no such resonances: there d stands for 2/s tanh(d s/2), about d/(1+(d s)^2/12). The
    short elements at an open end reach them, so that jump needs the bound; the other does
    not. The weight is the strength of the resonance, which keeps the law continuous at beta = 1.
    """
    beta = complex(beta)
    return tuple(min(1., max(0., value.real)) for value in (1.-1./beta, 1.-beta))


class LayerJumps:
    """The jumps of flux and field across a thin layer, for its Galerkin equations.

    With M the mass matrix, K the stiffness matrix and P, Q = M + weight d^2/12 K:
    flux jump -(k0^2 d (alpha-1) + d (1-1/beta) K P^-1) of the tested mean field, and
    Q times the field jump = d (beta-1) times the tested mean flux.
    """
    def __init__(self, mesh, mass, k0, alpha, beta, d):
        ids = np.asarray([element.node_ids for element in mesh.elements])
        slopes = np.array([1., -1., -1., 1.])/np.asarray([element.length for element in mesh.elements])[:, None]
        entries = np.repeat(ids, 2, axis=1).ravel(), np.tile(ids, (1, 2)).ravel()
        stiffness = coo_matrix((slopes.ravel(), entries), shape=mass.shape).tocsr()
        flux_bound, field_bound = jump_bounds(beta)
        self.coefficient = k0**2*d*(alpha-1.)
        self.normal = d*(1.-1./beta)*stiffness
        self.solve = splu((mass+flux_bound*d*d/12.*stiffness).tocsc()).solve
        self.field_mass = (mass+field_bound*d*d/12.*stiffness).tocsr()

    def flux(self, tested):
        """The flux jump of a tested mean field, with its sign reversed."""
        return self.coefficient*tested+self.normal @ self.solve(tested)


@timed_stage("thin_layer_operators_and_solve")
def solve_thin_layer_fields(mesh, k0, incidence_angles_deg, polarization,
                            epsilon, permeability, thickness_m, *,
                            observation_angles_deg=None,
                            condition_diagnostics=None, order=8, _resource_record=None,
                            per_incidence=False, receive_cut=None):
    """Return width, stored complex field, residual and approximation evidence.

    The default residual is a scalar maximum. Set per_incidence to keep
    all residuals. A receive_cut callback consumes each receiver vector
    and replaces the returned width and field grids with None.

    The midsurface is a smooth closed curve or an open sheet. Junctions with
    other material models are deliberately not inferred from this API.
    """
    import ghost_backend.twod.solver as rcs
    eps, mu, d, electrical = validate_thin_layer(epsilon, permeability, thickness_m, k0)
    pol = str(polarization).upper()
    if pol not in {"TM", "TE"}:
        raise ValueError("Thin layer polarization must be TM or TE.")
    from .thin_layer_qualification import local_bulk_reference
    local_reference = local_bulk_reference(eps, mu, d, k0, pol)
    mesh = _continuous_oriented_mesh(mesh)
    n = len(mesh.nodes)
    alpha, beta = (eps, mu) if pol == "TM" else (mu, eps)
    B = d * (beta - 1.0)
    angles = np.asarray(incidence_angles_deg, float).reshape(-1)
    if n == 0 or not angles.size or not np.all(np.isfinite(angles)):
        raise ValueError("A thin-layer solve needs a mesh and finite incidence angles.")
    if receive_cut is not None and observation_angles_deg is None:
        raise ValueError('A cut consumer requires observation angles.')
    if observation_angles_deg is not None:
        observation_angles_deg = np.asarray(observation_angles_deg, float).reshape(-1)
        if not observation_angles_deg.size or not np.all(np.isfinite(observation_angles_deg)):
            raise ValueError('A thin-layer solve needs finite observation angles.')


    curvature_ratio = _thickness_curvature_ratio(mesh, d)

    zero_contrast = eps == 1 and mu == 1
    dofs = 0 if zero_contrast else n if B == 0 else 2*n
    if _resource_record is None:
        # Standalone mesh API has no enclosing formulation admission.
        resources = dict(formulation='thin_dielectric_layer', analytic_zero=zero_contrast)
        from ghost_backend.compressed.runtime import enabled as compressed_enabled
        if compressed_enabled() and not zero_contrast:
            from ghost_backend.compressed.memory import geometry_storage
            resources['compressed_storage'] = geometry_storage(mesh, None, pol,
                'thin_dielectric_layer', k0, (eps,mu,d), dofs)
    else:
        # Preserve the admitted operator family and sampled geometry at the live recheck.
        resources = dict(_resource_record)
    required = rcs._estimate_memory_gb(n, False, system_dofs=dofs,
        n_rhs=len(angles), dense_resources=resources, activate_memory_plan=True)
    evidence = {
        'model': 'first_order_isotropic_transmitting_layer',
        'normal_polarization_terms': True,
        'thickness_m': d, 'electrical_thickness': electrical,
        'thickness_curvature_ratio': curvature_ratio,
        'curvature_geometry': 'collinear_coalesced_midsurface',
        'maximum_geometric_turn_deg': mesh.maximum_turn_deg,
        'smooth_midsurface_assumed': True,
        'unknowns': dofs,
        'estimated_peak_gib': required,
        'zero_field_jump_eliminated': B == 0,
        'zero_contrast_eliminated': zero_contrast,
        'approximation_error_certified': False,
        'local_bulk_reference': local_reference,
        'limits': ('electrical thickness <= 0.15; thickness/implied radius <= 0.05; '
                   'local bulk-slab propagating-wave and in-domain sheet-mode comparisons passed; '
                   'smooth midsurface with fine faceting assumed; '
                   'validate against bulk for application'),
    }
    limit = rcs._solve_memory_limit_gb()
    if required > limit:
        raise MemoryError(rcs._memory_gate_message(required, limit, 'Thin-layer solve', unit='GiB'))
    if zero_contrast:
        shape = len(angles) if observation_angles_deg is None else (len(angles), len(observation_angles_deg))
        if receive_cut is None:
            field = np.zeros(shape, complex)
        else:
            cut = np.zeros(len(observation_angles_deg), complex)
            for index in range(len(angles)):
                receive_cut(index, cut, 0.)
        if condition_diagnostics is not None:
            condition_diagnostics.update(condition_est=1., condition_method='analytic_zero_contrast',
                linear_backward_error=0., linear_backward_error_limit=rcs.DENSE_LINEAR_BACKWARD_ERROR_MAX)
        residual = np.zeros(len(angles)) if per_incidence else 0.
        if receive_cut is not None:
            return None, None, residual, evidence
        return rcs._rcs_sigma_from_amp(field, k0), field, residual, evidence

    from ghost_backend.twod.assembly.mass import sparse_mass, add_mass
    from ghost_backend.twod.assembly.kernels import incident_loads
    from ghost_backend.compressed.runtime import enabled, thin
    if enabled():
        matrix,rhs_builder=thin(mesh,k0,pol,eps,mu,d,order)
        widths,field,residual,_=rcs._solve_fields(mesh,matrix,k0,angles,rhs_builder,condition_diagnostics,
            'thin dielectric layer',observation_angles=observation_angles_deg,order=order,receive_cut=receive_cut,
            second_potential='DLP' if B!=0 else None)
        return widths, field, residual if per_incidence else float(np.max(residual)), evidence
    if B == 0:
        S, _ = rcs._assemble_linear_operator_matrices(mesh, k0, obs_normal_deriv=False,
            compute_double_layer=False, obs_order=order, src_order=order)
        coefficient = k0**2*d*(alpha-1.)
        matrix = S
        S = K = None
        matrix *= coefficient
        add_mass(matrix, mesh)
        def rhs_builder(batch):
            bu, _ = incident_loads(mesh, k0, batch, want_dn=False)
            bu *= -coefficient
            return bu
    else:
        matrix = np.zeros((2*n, 2*n), complex, order='F')
        S, K = rcs._assemble_linear_operator_matrices(mesh, k0, obs_normal_deriv=False,
            obs_order=order, src_order=order, single_layer_destination=matrix[:n, :n],
            double_layer_destination=matrix[:n, n:])
        jumps = LayerJumps(mesh, sparse_mass(mesh), k0, alpha, beta, d)

        for start in range(0, n, 64):
            stop = min(start+64, n)
            matrix[n:, start:stop] = B * K.T[:, start:stop]


        for start in range(0, n, 64):
            stop = min(start+64, n)
            matrix[:n, start:stop] = jumps.flux(S[:, start:stop])
            matrix[:n, n+start:n+stop] = jumps.flux(K[:, start:stop])
        S = K = None
        add_mass(matrix[:n, :n], mesh)
        W = rcs._assemble_linear_hypersingular_matrix(mesh, k0, obs_order=order,
            src_order=order, destination=matrix[n:, n:])
        W *= -B
        W = None
        bounded = jumps.field_mass.tocoo()
        matrix[n+bounded.row, n+bounded.col] += bounded.data
        endpoints = rcs._geometric_sheet_endpoint_nodes(mesh)
        matrix[n+endpoints, :] = 0
        matrix[n+endpoints, n+endpoints] = 1
        def rhs_builder(batch):
            bu, bq = incident_loads(mesh, k0, batch)
            rhs = np.empty((2*n, len(batch)), complex)
            rhs[:n] = -jumps.flux(bu)
            rhs[n:] = -B * bq
            rhs[n+endpoints] = 0
            return rhs
    widths, field, residual, _ = rcs._solve_fields(mesh, matrix, k0, angles,
        rhs_builder, condition_diagnostics, "thin dielectric layer",
        observation_angles=observation_angles_deg, order=order, receive_cut=receive_cut,
        second_potential='DLP' if B != 0 else None)
    return widths, field, residual if per_incidence else float(np.max(residual)), evidence
