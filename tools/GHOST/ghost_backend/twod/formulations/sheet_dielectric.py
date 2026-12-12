"""Transmitting electric sheets in air with disjoint solid dielectric bodies.

Each dielectric contour has an exterior (D + ikS) density and its own
interior S density. Sheet sources radiate into the common exterior only.
TM uses a single layer for the longitudinal current. TE uses a double
layer for the jump of the longitudinal magnetic field. At a junction with
an insulating solid both lips see the same interior magnetic trace, so the
TE jump terminates at zero. A TM current runs parallel to the junction and
has no such constraint. Neither unknown is a dielectric source density.
"""
import numpy as np

from ghost_backend.twod.constants import EPS, ETA0
from ghost_backend.twod.assembly.mass import sparse_mass


def matches(infos):
    return (bool(infos) and {int(i.seg_type) for i in infos} == {1, 3}
            and all(i.bc_kind == 'transmission' for i in infos))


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
        """Apply physical trace equations on arbitrary permuted row/column subsets."""
        result = np.zeros((len(rows), len(cols)), complex)
        outside = np.flatnonzero(cols < self.nn)
        inside = np.flatnonzero(cols >= self.nn)
        for derivative in (False, True):
            tests = np.flatnonzero(self.derivative[rows] == derivative)
            if not len(tests):
                continue
            r = self.ids[rows[tests]]
            if len(outside):
                c = cols[outside]
                mass = oracle.mass[r, :][:, c].toarray()
                # Exterior field and negative exterior normal derivative.
                block = (.5*self.eta if derivative else .5) * mass
                block[:, self.region[c] < 0] = 0
                for op, weights in (('W' if derivative else 'K', self.d),
                                    ('KP' if derivative else 'S', self.s)):
                    active = np.flatnonzero(weights[c])
                    if len(active):
                        selected = c[active]
                        sign = -1 if op == 'KP' else 1
                        block[:, active] += oracle.primitive(op, r, selected) * (sign*weights[selected])
                block -= self.sheet_mass[r, :][:, c].toarray()
                result[np.ix_(tests, outside)] = block
            if not len(inside):
                continue
            interior = self.ids[cols[inside]]
            for index in np.intersect1d(self.region[r], self.region[interior]):
                a = np.flatnonzero(self.region[r] == index)
                b = np.flatnonzero(self.region[interior] == index)
                _, wave, ratio = self.components[index]
                rr, cc = r[a], interior[b]
                if derivative:
                    block = ratio*(oracle.primitive('KP', rr, cc, k=wave)
                                   + .5*oracle.mass[rr, :][:, cc].toarray())
                else:
                    block = -oracle.primitive('S', rr, cc, k=wave)
                result[np.ix_(tests[a], inside[b])] = block
        pins = np.flatnonzero(np.isin(rows, self.ends))
        result[pins] = rows[pins, None] == cols[None, :]
        result *= self.row_scale[rows, None]
        result *= self.col_scale[None, cols]
        return result

    def rhs(self, mesh, k0, angles):
        from ghost_backend.twod.assembly.kernels import incident_loads
        u, dn = incident_loads(mesh, k0, angles)
        rhs = -u[self.ids]
        rhs[self.derivative] = dn[self.ids[self.derivative]]
        rhs[self.ends] = 0.
        rhs *= self.row_scale[:, None]
        return rhs


def solve(mesh, infos, pol, k0, angles, diagnostics, **options):
    from ghost_backend.compressed.coefficients import NativeOracle
    from ghost_backend.compressed.runtime import enabled, build, checkpoint
    from ghost_backend.twod.solver import _solve_fields
    oracle = NativeOracle(mesh, infos, pol, k0, 'sheet_dielectric')
    layout = oracle.mixed
    xy = coordinates(mesh, layout.body)
    if enabled():
        from ghost_backend.compressed.pilots import attach
        attach(oracle, mesh, infos, pol, 'sheet_dielectric', k0)
        matrix = build(oracle, xy)
    else:
        # Keep the dense reference within one owned system plus bounded queries.
        matrix = np.empty((layout.n, layout.n), complex, order='F')
        ids = np.arange(layout.n)
        for j in range(0, layout.n, 512):
            for i in range(0, layout.n, 512):
                checkpoint()
                matrix[i:i+512, j:j+512] = oracle.get(ids[i:i+512], ids[j:j+512])
    source_s = layout.s * layout.col_scale[:layout.nn]
    return _solve_fields(mesh, matrix, k0, angles,
        lambda batch: layout.rhs(mesh, k0, batch), diagnostics, 'sheet and dielectric transmission',
        potential='DLP', density_builder=lambda x: layout.d[:, None]*x[:layout.nn],
        second_potential='SLP', second_density_builder=lambda x: source_s[:, None]*x[:layout.nn],
        coordinates=xy, coordinate_blocks=((0, layout.nn), (layout.nn, len(layout.body))),
        adaptive_routes=((np.arange(layout.nn), 0), (layout.body, layout.nn)), **options)
