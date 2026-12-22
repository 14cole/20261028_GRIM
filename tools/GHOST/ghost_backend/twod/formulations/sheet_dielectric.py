"""Transmitting electric sheets in air with disjoint solid dielectric bodies.

Each dielectric contour has an exterior (D + ikS) density and its own
interior S density. Sheet sources radiate into the common exterior only.
TM uses a single layer for the longitudinal current. TE uses a double
layer for the jump of the longitudinal magnetic field. At a junction with
an insulating solid both lips see the same interior magnetic trace, so the
TE jump terminates at zero. A TM current runs parallel to the junction and
has no such constraint. Neither unknown is a dielectric source density.
"""
import math
import warnings

import numpy as np

from ghost_backend.twod.constants import C0, EPS, ETA0
from ghost_backend.twod.assembly.mass import sparse_mass


def matches(infos):
    return (bool(infos) and {int(i.seg_type) for i in infos} == {1, 3}
            and all(i.bc_kind == 'transmission' for i in infos))


JUNCTION_WARNING = (
    "TE/VV mesh certification is junction-limited at a sheet endpoint on a dielectric "
    "body. The local singularity can leave a large field error even when two meshes "
    "agree. Use a specified mesh and check contact refinement independently."
)


GAP_WARNING = (
    "TE/VV mesh certification is junction-limited at a free sheet endpoint near a "
    "high-permittivity dielectric. Keep the air gap open and refine both facing "
    "boundaries independently on a specified mesh."
)


class JunctionLimitedError(ValueError):
    """A specified mesh remains available, but TE cannot be certified."""

    junction_limited = True


def junction_warning(records):
    """Prefer the gap advisory when contact-only refinement would be misleading."""
    if any(c.get('kind') == 'air_gap' for c in records):
        return GAP_WARNING
    return JUNCTION_WARNING


def junction_error(records):
    flagged = [c for c in records if c['junction_limited']]
    message = junction_warning(flagged)
    if flagged:
        message = f"At {flagged[0]['frequency_ghz']:.12g} GHz, " + message
    return JunctionLimitedError(message)


def _gap_records(free, panels, frequency_ghz):
    """Nearest sensitive segment per free end. A gap never creates a weld."""
    if not free or not panels:
        return []
    # Free-space wavelength keeps the test independent of endpoint grading.
    limit = C0 / (frequency_ghz * 1.e9 * 50.)
    starts = np.asarray([e.p0 for e, _, _ in panels])
    directions = np.asarray([e.tangent for e, _, _ in panels])
    lengths = np.asarray([e.length for e, _, _ in panels])
    records = []
    for point, length in free:
        # Projection onto finite panels includes their interiors and corners.
        offsets = point - starts
        along = np.clip(np.einsum('ij,ij->i', offsets, directions), 0., lengths)
        delta = offsets - along[:, None] * directions
        squared = np.einsum('ij,ij->i', delta, delta)
        i = int(np.argmin(squared))
        gap = math.sqrt(squared[i])
        if gap <= limit:
            _, eps_abs, nu = panels[i]
            records.append(dict(kind='air_gap', frequency_ghz=float(frequency_ghz),
                                polarization='TE', point_m=list(map(float, point)),
                                nearest_point_m=list(map(float, point - delta[i])),
                                gap_m=gap, screen_distance_m=float(limit), eps_abs=eps_abs,
                                normal_nu=nu, junction_limited=True,
                                panel_lengths_m=[float(length), float(lengths[i])]))
    return records


def screen_junctions(mesh, infos, frequency_ghz, notices, certifying):
    """Screen welded contacts and nearby free ends on the current TE mesh."""
    from ghost_backend.twod.geometry import SHEET_JUNCTION_NU_LIMIT, _wedge_exponent, sheet_junction_nu

    # The sheet and body have separate unknowns but common geometric keys.
    # Only unmatched sheet ends survive. Branches are rejected by _components.
    ends = {}
    for e in mesh.elements:
        if e.seg_type == 1:
            for i in (0, 1):
                node = mesh.nodes[e.node_ids[i]]
                if node.key in ends:
                    del ends[node.key]
                else:
                    ends[node.key] = (node.xy, e.tangent if i == 0 else -e.tangent, e.length)
    if not ends:
        return []
    incoming, outgoing = {}, {}
    for e, info in zip(mesh.elements, infos):
        if e.seg_type != 3:
            continue
        a, b = (mesh.nodes[node].key for node in e.node_ids[:2])
        if a in ends:
            outgoing[a] = (e, abs(complex(info.eps_plus)))
        if b in ends:
            incoming[b] = e

    records, free = [], []
    for key, (point, tangent, length) in ends.items():
        if key not in outgoing or key not in incoming:
            free.append((point, length))
            continue
        after, eps_abs = outgoing[key]
        before = incoming[key]
        # The solid is on the left of the internally oriented body. Walk
        # counterclockwise from the sheet through air, solid, then air.
        card, start, stop = (math.atan2(t[1], t[0]) for t in
                             (tangent, after.tangent, -before.tangent))
        sectors = [((start - card) % math.tau, 1.0),
                   ((stop - start) % math.tau, 1.0 / max(eps_abs, EPS)),
                   ((card - stop) % math.tau, 1.0)]
        normal_nu = sheet_junction_nu(eps_abs)
        wedge_nu = _wedge_exponent(sectors, True, 'TE')
        records.append(dict(kind='welded', frequency_ghz=float(frequency_ghz), polarization='TE',
                            point_m=list(map(float, point)), eps_abs=eps_abs,
                            normal_nu=normal_nu, wedge_nu=wedge_nu,
                            junction_limited=min(normal_nu, wedge_nu) < SHEET_JUNCTION_NU_LIMIT,
                            panel_lengths_m=[float(v) for v in (length, before.length, after.length)]))
    if free:
        # Filter by material before the nearest-panel query. A closer
        # low-contrast face must not hide a sensitive one.
        sensitive = []
        for e, info in zip(mesh.elements, infos):
            if e.seg_type == 3:
                eps_abs = abs(complex(info.eps_plus))
                nu = sheet_junction_nu(eps_abs)
                if nu < SHEET_JUNCTION_NU_LIMIT:
                    sensitive.append((e, eps_abs, nu))
        records.extend(_gap_records(free, sensitive, frequency_ghz))
    if any(c['junction_limited'] for c in records):
        notices.warn_once(junction_warning(records))
        if certifying:
            # Avoid assembling a matrix that could never pass certification.
            raise junction_error(records)
    return records


def body_nodes(mesh):
    return np.unique([n for e in mesh.elements if e.seg_type == 3 for n in e.node_ids])


def coordinates(mesh, body):
    points = np.asarray([node.xy for node in mesh.nodes])
    return np.vstack((points, points[body]))


def _components(mesh, infos, pol):
    """Do not propagate an interior potential between disconnected bodies,
    even when both use the same material number.
    """
    outgoing, incoming, sheet_degree = {}, set(), {}
    sheet_ends = {}
    for element, info in zip(mesh.elements, infos):
        a, b = element.node_ids[:2]
        if info.seg_type == 1:
            for node in (a, b):
                key = mesh.nodes[node].key
                sheet_degree[key] = sheet_degree.get(key, 0) + 1
                sheet_ends[key] = node
            continue
        if a in outgoing or b in incoming:
            raise ValueError('Mixed sheet/dielectric requires simple oriented TYPE 3 loops.')
        outgoing[a] = (element, info)
        incoming.add(b)
    if incoming != outgoing.keys():
        raise ValueError('Mixed sheet/dielectric requires closed TYPE 3 loops.')
    body_keys = {mesh.nodes[node].key for node in incoming}
    if len(body_keys) != len(incoming):
        raise ValueError('Dielectric bodies must be disjoint in a mixed sheet scene.')
    if any(d > 2 or (d != 1 and key in body_keys) for key, d in sheet_degree.items()):
        raise ValueError('Only nonbranching sheets ending at a dielectric boundary are supported.')
    ends = [sheet_ends[key] for key, degree in sheet_degree.items() if degree == 1]
    components = []
    for start in sorted(incoming):
        if start not in outgoing:
            continue
        node = start
        origin = mesh.nodes[start].xy
        area = 0.
        first = outgoing[start][1]
        medium = first.mu_plus if pol == 'TM' else first.eps_plus
        if abs(medium) <= EPS:
            raise ValueError('Singular interior parameter for sheet/dielectric transmission.')
        nodes = []
        while True:
            element, info = outgoing.pop(node)
            if info.plus_region != first.plus_region:
                raise ValueError('Each TYPE 3 loop must enclose a single homogeneous material.')
            x, y = element.p0 - origin
            u, v = element.p1 - origin
            area += x*v - y*u
            nodes.extend((node, *element.node_ids[2:]))
            node = element.node_ids[1]
            if node == start:
                break
        # _apply_user_convention_flip reverses TYPE 3 before meshing.
        if area <= 0:
            raise ValueError('Mixed sheet/dielectric requires solid clockwise contours without cavities.')
        components.append((np.asarray(nodes, int), complex(first.k_plus), 1 / medium))
    return components, np.asarray(ends if pol == 'TE' else [], int)


class Layout:
    """One exterior unknown per node, then one extra unknown per body node."""

    def __init__(self, mesh, infos, pol, k0):
        if not matches(infos):
            raise ValueError('Expected ordinary impedance sheets and TYPE 3 solids.')
        self.components, self.ends = _components(mesh, infos, pol)
        self.nn = len(mesh.nodes)
        self.body = body_nodes(mesh)
        self.ids = np.r_[np.arange(self.nn), self.body]
        self.n = len(self.ids)
        self.region = np.full(self.nn, -1, int)
        for index, (nodes, _, _) in enumerate(self.components):
            self.region[nodes] = index
        solid = self.region >= 0
        self.derivative = np.r_[~solid if pol == 'TE' else np.zeros(self.nn, bool),
                                np.ones(len(self.body), bool)]
        # Normalize trace tests by local basis support. Near contact,
        # graded panels can be four orders of magnitude shorter than
        # ordinary panels. An unscaled tiny trace residual can then hide
        # a much larger local field error. Apply the same scale to b.
        support = np.zeros(self.nn)
        for element in mesh.elements:
            support[list(element.node_ids)] += element.length
        self.row_scale = np.where(self.derivative, 1., 2. / support[self.ids])
        # Single-layer densities have units of field per length. Express
        # them in units of k0 so the whole system is dimensionless.
        self.col_scale = np.r_[np.where(solid | (pol == 'TE'), 1., k0),
                               np.full(len(self.body), k0)]
        self.eta = 1j * k0
        self.s = np.where(solid, self.eta, 1. if pol == 'TM' else 0.)
        self.d = np.where(solid, 1., 0. if pol == 'TM' else 1.)
        z = np.array([i.robin_impedance if i.seg_type == 1 else 0. for i in infos], complex)
        self.sheet_mass = sparse_mass(mesh, z / (self.eta*ETA0) if pol == 'TM'
                                     else (self.eta/ETA0)*z)

    def tile(self, oracle, rows, cols):
        """Apply both trace equations to arbitrary permuted row and column subsets."""
        result = np.zeros((len(rows), len(cols)), complex)
        trace, flux = (np.flatnonzero(self.derivative[rows] == value) for value in (False, True))
        r, q = self.ids[rows[trace]], self.ids[rows[flux]]
        outside = np.flatnonzero(cols < self.nn)
        inside = np.flatnonzero(cols >= self.nn)
        if len(outside):
            c = cols[outside]
            single, double = np.flatnonzero(self.s[c]), np.flatnonzero(self.d[c])
            if oracle.query_cache is None:
                s, kp, d, w = _layers(oracle, oracle.k0, r, q, c[single], c[double])
            else:
                s, kp, d, w = self._paired_layers(oracle, rows, c, single, double)
            for tests, nodes, jump, first, second, sign in (
                    (trace, r, .5, d, s, 1), (flux, q, .5*self.eta, w, kp, -1)):
                if not len(tests):
                    continue
                block = jump * oracle.mass[nodes, :][:, c].toarray()
                block[:, self.region[c] < 0] = 0
                block[:, double] += first * self.d[c[double]]
                block[:, single] += second * (sign*self.s[c[single]])
                block -= self.sheet_mass[nodes, :][:, c].toarray()
                result[np.ix_(tests, outside)] = block
        if len(inside):
            interior = self.ids[cols[inside]]
            for index in np.intersect1d(self.region[self.ids[rows]], self.region[interior]):
                a, b = np.flatnonzero(self.region[r] == index), np.flatnonzero(self.region[q] == index)
                j = np.flatnonzero(self.region[interior] == index)
                _, wave, ratio = self.components[index]
                cc = interior[j]
                # Both traces of the same interior surface are common to TE
                # and TM. Apply the material ratio after retrieving the tile.
                cache = oracle.query_cache
                key = ('mixed_interior', index, wave)
                if cache is not None and key in cache:
                    s, kp = cache[key]
                else:
                    s, kp, _, _ = _layers(oracle, wave, r[a], q[b], cc, [])
                    if cache is not None:
                        cache[key] = s, kp
                result[np.ix_(trace[a], inside[j])] = -s
                if len(b):
                    kp = kp + .5 * oracle.mass[q[b], :][:, cc].toarray()
                    result[np.ix_(flux[b], inside[j])] = ratio * kp
        pins = np.flatnonzero(np.isin(rows, self.ends))
        result[pins] = rows[pins, None] == cols[None, :]
        result *= self.row_scale[rows, None]
        result *= self.col_scale[None, cols]
        return result

    def _paired_layers(self, oracle, rows, c, single, double):
        """Consume the same four layer blocks with different sheet tests.

        PairedNativeOracle gives both targets identical ordered queries and
        owns an empty cache for that query only. Keep TE pins and mass terms
        outside the cache. Sheet tests are trace in TM and flux in TE.
        """
        cache = oracle.query_cache
        key = 'mixed_exterior'
        if key not in cache:
            tests = self.ids[rows]
            solid = self.region[tests] >= 0
            r = tests[rows < self.nn]
            q = tests[(rows >= self.nn) | ~solid]
            cache[key] = (_layers(oracle, oracle.k0, r, q, c, c),
                          np.flatnonzero(self.region[r] >= 0), np.flatnonzero(self.region[q] >= 0))
        (s, kp, d, w), tr, fl = cache[key]

        def select(value, row_ids, col_ids):
            if len(row_ids) == len(value):
                return value if len(col_ids) == value.shape[1] else value[:, col_ids]
            if len(col_ids) == value.shape[1]:
                return value[row_ids]
            return value[np.ix_(row_ids, col_ids)]

        if oracle.pol == 'TE':
            return select(s, tr, single), kp if len(single) == len(c) else kp[:, single], select(d, tr, double), w
        return s, select(kp, fl, single), d if len(double) == len(c) else d[:, double], select(w, fl, double)

    def rhs(self, mesh, k0, angles):
        from ghost_backend.twod.assembly.kernels import incident_loads
        u, dn = incident_loads(mesh, k0, angles)
        rhs = -u[self.ids]
        rhs[self.derivative] = dn[self.ids[self.derivative]]
        rhs[self.ends] = 0.
        rhs *= self.row_scale[:, None]
        return rhs


def _layers(oracle, k, trace, flux, single, double):
    """One quadrature traversal for S, K-prime, D and Maue W at one wavenumber."""
    from ghost_backend.twod.assembly.compact import CompactOperator
    from ghost_backend.twod.solver import _assemble_linear_operator_matrices_multi
    # D is obtained from reverse K-prime pairs. Unequal rules require a
    # separate source-normal integration. A single requested layer needs
    # no fusion or extra destinations.
    if (oracle.obs_order != oracle.src_order or
            (not len(trace) or not len(flux)) and (not len(single) or not len(double))):
        return (oracle.primitive('S', trace, single, k=k),
                oracle.primitive('KP', flux, single, k=k),
                oracle.primitive('K', trace, double, k=k),
                oracle.primitive('W', flux, double, k=k))

    s, kp, d, w = (CompactOperator(oracle.nn, rows, cols)
                   for cols in (single, double) for rows in (trace, flux))
    _assemble_linear_operator_matrices_multi(
        oracle.mesh, k, True, [None], obs_order=oracle.obs_order, src_order=oracle.src_order,
        compute_single_layer=bool(s.values.size), compute_double_layer=bool(kp.values.size),
        output_node_ids_many=[(trace, single)], operator_outputs=[(s, kp)],
        additional_operator_outputs=[(d, w)] if len(double) else None,
        prepared_geometry=oracle.geometry)
    return s.values, kp.values, d.values, w.values


def _dense_matrix(oracle):
    """Keep a single owned matrix across adjacent TE and TM solves."""
    from ghost_backend.twod.assembly.session import current_session, system_key
    from ghost_backend.compressed.runtime import checkpoint
    layout = oracle.mixed
    session = current_session()
    share = session is not None and session.copolarized
    if share:
        key = system_key(oracle.mesh, oracle.infos, 'sheet_dielectric', oracle.obs_order, oracle.src_order)
    previous = session.take(key, oracle.pol) if share else None
    ids = np.arange(layout.n)
    exterior = ids[:layout.nn]

    def fill(rows, cols):
        for j in range(0, len(cols), 512):
            for i in range(0, len(rows), 512):
                checkpoint()
                rr, cc = rows[i:i+512], cols[j:j+512]
                matrix[np.ix_(rr, cc)] = oracle.get(rr, cc)

    if previous is not None:
        matrix, old = previous
        # Exterior body traces and interior S are identical. Only the
        # interior derivative rows change from 1/eps to 1/mu. Off-body
        # entries of this block are zero, even for repeated material IDs.
        ratios = np.asarray([component[2] for component in layout.components])
        matrix[layout.nn:, layout.nn:] *= (ratios / old)[layout.region[layout.body], None]
        sheet = exterior[layout.region < 0]
        fill(sheet, exterior)
        body_rows = np.column_stack((layout.body, ids[layout.nn:])).ravel()
        fill(body_rows, sheet)
        return matrix

    matrix = np.empty((layout.n, layout.n), complex, order='F')
    # Keep both tests on a physical body node in the same row tile. The
    # kernel traversal can then serve its trace and flux together even if
    # their global equation numbers are thousands of positions apart.
    fill(np.argsort(layout.ids, kind='stable'), ids)
    if share and oracle.pol == 'TE':
        session.save(key, 'TE', (matrix, np.asarray([c[2] for c in layout.components])))
    return matrix


def _shared_matrix(oracle, xy, session, mode):
    """Try adjacent monostatic operators. Keep the material equations independent."""
    from ghost_backend.twod.assembly.session import system_key
    from ghost_backend.compressed.coefficients import NativeOracle, PairedNativeOracle
    from ghost_backend.compressed import runtime, skeleton_fields
    from ghost_backend.compressed.sheet_spool import SheetSpool
    from ghost_backend.execution.metrics import timed_stage

    def key(infos):
        return system_key(oracle.mesh, infos, 'compressed_sheet_dielectric',
                          oracle.obs_order, oracle.src_order)

    if oracle.pol == 'TM':
        previous = session.take(key(oracle.infos), 'TM')
        return previous.load() if isinstance(previous, SheetSpool) else previous

    partner = session.compressed_partner
    if (oracle.pol != 'TE' or partner is None or partner[0] is not oracle.mesh
            or not matches(partner[1])):
        return None
    session.compressed_partner = None
    other = NativeOracle(oracle.mesh, partner[1], 'TM', oracle.k0, oracle.kind,
                         oracle.obs_order, oracle.src_order)
    left, right = oracle.mixed, other.mixed
    if (not np.array_equal(left.region, right.region) or not np.array_equal(left.ids, right.ids)
            or [c[1] for c in left.components] != [c[1] for c in right.components]):
        return None

    paired = PairedNativeOracle(oracle, other)
    paired.retry_individually = True
    if skeleton_fields.selected():
        # Nothing is stored, so nothing is spooled either.
        pair, _ = skeleton_fields.operators(paired, xy, runtime.checkpoint)
        if pair is not None:
            session.save(key(partner[1]), 'TE', pair[1])
            return pair[0]
        if mode == 'separate' or not runtime.hierarchical_selected(oracle.n):
            return None
    spool = None
    if mode == 'disk':
        spool = SheetSpool.try_open()
        if spool is None:
            return None
    try:
        paired.partner_spool = spool
        pair, reason = timed_stage('compressed_assembly')(runtime.hierarchical)(paired, xy)
        if pair is None:
            if reason and reason.startswith(('HMatrixRejected:', 'OperatorIntegrityError:')):
                warnings.warn('Joint sheet assembly rejected. Retrying TE and TM independently. '
                              + reason, RuntimeWarning, stacklevel=2)
            return None
        if spool is not None:
            spool.finish(pair[1])
        for matrix in pair:
            matrix.evidence['sheet_partner_storage'] = mode
        pending = spool if spool is not None else pair[1]
        pair[0].reserved_partner_bytes = runtime.payload_bytes(pending)
        session.save(key(partner[1]), 'TE', pending)
        spool = None  # The session now owns the file until the matching TM solve.
        return pair[0]
    finally:
        if spool is not None:
            spool.close()


def _compressed_matrix(oracle, xy):
    from ghost_backend.twod.assembly.session import current_session
    from ghost_backend.compressed import runtime, skeleton_fields
    from ghost_backend.compressed.pilots import attach
    from ghost_backend.execution.options import integrity_tile_retry, sheet_pairing, sheet_tile_retry

    attach(oracle, oracle.mesh, oracle.infos, oracle.pol, 'sheet_dielectric', oracle.k0)
    retry = sheet_tile_retry.get() or integrity_tile_retry.get()
    if retry:
        # Reprice this polarization against live RAM before creating any tiles.
        return runtime.build(oracle, xy, tile_reason=retry)
    session = current_session()
    mode = sheet_pairing()
    if (session is not None and session.copolarized and (skeleton_fields.selected()
            or mode != 'separate' and runtime.hierarchical_selected(oracle.n))):
        from ghost_backend.compressed.sheet_spool import SheetScratchError
        try:
            matrix = _shared_matrix(oracle, xy, session, mode)
            if matrix is not None:
                return matrix
        except (SheetScratchError, MemoryError) as exc:
            if mode != 'disk' or (isinstance(exc, MemoryError) and oracle.pol != 'TM'):
                raise
            warnings.warn(f'Rebuilding {oracle.pol} separately after TM scratch failure ({exc}).',
                          RuntimeWarning, stacklevel=2)
        # Leave the exception handler before retrying. A traceback can hold
        # the partially loaded TM operator and the joint assembly buffers.
        from ghost_backend.execution.memory_budget import admit_phase
        admit_phase('assembly')
    return runtime.build(oracle, xy)


def solve(mesh, infos, pol, k0, angles, diagnostics, **options):
    from ghost_backend.compressed.coefficients import NativeOracle
    from ghost_backend.compressed.runtime import enabled
    from ghost_backend.twod.solver import _solve_fields
    oracle = NativeOracle(mesh, infos, pol, k0, 'sheet_dielectric')
    layout = oracle.mixed
    xy = coordinates(mesh, layout.body)
    if enabled():
        matrix = _compressed_matrix(oracle, xy)
    else:
        matrix = _dense_matrix(oracle)
    source_s = layout.s * layout.col_scale[:layout.nn]
    return _solve_fields(mesh, matrix, k0, angles,
        lambda batch: layout.rhs(mesh, k0, batch), diagnostics, 'sheet and dielectric transmission',
        potential='DLP', density_builder=lambda x: layout.d[:, None]*x[:layout.nn],
        second_potential='SLP', second_density_builder=lambda x: source_s[:, None]*x[:layout.nn],
        coordinates=xy, coordinate_blocks=((0, layout.nn), (layout.nn, len(layout.body))),
        adaptive_routes=((np.arange(layout.nn), 0), (layout.body, layout.nn)), **options)
