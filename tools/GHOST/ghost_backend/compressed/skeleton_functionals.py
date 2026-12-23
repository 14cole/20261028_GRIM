"""Row and column functionals of every compressed formulation, per region wavenumber.

Away from the diagonal each coefficient of a boundary system is

    A[i, j] = sum_m  R_m[i] G_m C_m[j],

where medium ``m`` has one wavenumber, ``R_m[i]`` tests a field with
``u*phi + n*phi*d/dn`` over the panels of unknown ``i`` and ``C_m[j]`` radiates
the single and double layers ``s*phi`` and ``d*phi``. The skeleton backend
needs nothing else about a formulation. The description is written by hand from
the assembly code and compared with its coefficients in the tests, for every
formulation; a run only compares the coefficients between its sampled unknowns
(``SkeletonSolver._compare``).
"""
import numpy as np
from ghost_backend.twod.basis import values as basis_values
from ghost_backend.twod.constants import EPS


class Unsupported(ValueError):
    """The formulation has no separated description; the caller keeps its other backend."""


class Medium:
    """Functionals of one wavenumber as (dof, element, local, value, normal) entries.

    ``incident``: an incident plane wave enters through these rows (b = -R[u_inc]).
    ``radiates``: these columns produce the far field.
    """
    def __init__(self, k, incident=False, radiates=None):
        self.k = complex(k)
        self.incident, self.radiates = incident, incident if radiates is None else radiates
        self.rows, self.cols = [], []

    def freeze(self, n):
        self.row, self.col = _pack(self.rows, n), _pack(self.cols, n)
        self.rows = self.cols = None
        return self


def _pack(items, n):
    if not items:
        items = [(np.empty(0, int),)*3 + (np.empty(0, complex),)*2]
    parts = [np.concatenate([np.broadcast_to(np.asarray(x[i]), np.shape(x[0])).ravel() for x in items])
             for i in range(5)]
    dof, elem, local, a, b = parts
    keep = (dof >= 0) & ((a != 0) | (b != 0))
    dof, elem, local, a, b = (x[keep] for x in (dof, elem, local, a.astype(complex), b.astype(complex)))
    order = np.lexsort((elem, dof))
    ptr = np.r_[0, np.cumsum(np.bincount(dof, minlength=n))]
    return dict(ptr=ptr, elem=elem[order], local=local[order], a=a[order], b=b[order])


def media_of(oracle):
    """(list of Medium, pinned dofs) for one polarization's coefficient oracle."""
    if not hasattr(oracle, 'layout') and not hasattr(oracle, 'kind'):
        raise Unsupported('coefficient source without panel functionals')
    ids = np.asarray([e.node_ids for e in oracle.mesh.elements], int)
    ne, q = ids.shape
    E, L = np.repeat(np.arange(ne)[:, None], q, 1), np.repeat(np.arange(q)[None], ne, 0)
    one, zero = np.ones(ids.shape, complex), np.zeros(ids.shape, complex)
    pinned = np.empty(0, int)
    if hasattr(oracle, 'layout'):
        return _regional(oracle, ids, E, L), pinned
    kind, nn = oracle.kind, oracle.nn
    if kind == 'robin':
        m = Medium(oracle.k0, True)
        pec = oracle.pec_nodes[ids]
        m.rows.append((ids, E, L, np.where(pec, 1, oracle.alpha[:, None]*one), np.where(pec, 0, one)))
        m.cols.append((ids, E, L, one, zero))
        return [m.freeze(oracle.n)], pinned
    if kind == 'dielectric':
        a, b = Medium(oracle.k0, True), Medium(oracle.k1)
        a.rows += [(ids, E, L, one, zero), (ids+nn, E, L, zero, -one)]
        a.cols.append((ids, E, L, 1j*oracle.k0*one, one))
        b.rows += [(ids, E, L, one, zero), (ids+nn, E, L, zero, -oracle.factor*one)]
        b.cols.append((ids+nn, E, L, -one, zero))
        return [a.freeze(oracle.n), b.freeze(oracle.n)], pinned
    if kind == 'sheet':
        m = Medium(oracle.k0, True)
        tm = oracle.pol == 'TM'
        where = np.where(np.isin(ids, oracle.endpoints), -1, ids)
        m.rows.append((where, E, L, one if tm else zero, zero if tm else -one))
        s, d = (one, zero) if tm else (zero, one)
        if oracle.combination is not None:
            from ghost_backend.twod.formulations.sheet import coupling_weight
            second = coupling_weight(oracle.pol, oracle.k0)*oracle.combination['node_sigma'][ids]
            s, d = (s, d + second) if tm else (s + second, d)
        m.cols.append((where, E, L, s, d))
        # Pinned ends have x = b = 0, so their columns never act.
        return [m.freeze(oracle.n)], np.asarray(oracle.endpoints, int)
    if kind == 'sheet_dielectric':
        lay = oracle.mixed
        inside = np.full(nn, -1, int); inside[lay.body] = np.arange(len(lay.body)) + nn
        rs, cs = lay.row_scale, lay.col_scale
        ends = np.isin(ids, lay.ends)
        outer, inner = np.where(ends, -1, ids), inside[ids]
        flux = lay.derivative[ids]
        inner_scale = np.where(inner >= 0, rs[inner], 0)
        a = Medium(oracle.k0, True)
        a.rows += [(outer, E, L, np.where(flux, 0, rs[ids]), np.where(flux, -rs[ids], 0)),
                   (inner, E, L, zero, -inner_scale*one)]
        a.cols.append((outer, E, L, lay.s[ids]*cs[ids], lay.d[ids]*cs[ids]*one))
        media = [a]
        for index, (_, k, ratio) in enumerate(lay.components):
            m = Medium(k)
            mine = lay.region[ids] == index
            m.rows += [(np.where(mine & ~ends, ids, -1), E, L, -rs[ids]*one, zero),
                       (np.where(mine, inner, -1), E, L, zero, ratio*inner_scale)]
            m.cols.append((np.where(mine, inner, -1), E, L, np.where(inner >= 0, cs[inner], 0)*one, zero))
            media.append(m)
        return [m.freeze(oracle.n) for m in media], np.asarray(lay.ends, int)
    raise Unsupported('no separated description of the {} equations'.format(kind))


def two_laws(interface, ids):
    """Whether the impedance law of a panel differs from that of its nodes on a conductor.

    Single layers use the law of the panel, double layers that of the node
    (combined_regions._route_conductor_rows). A taper, or a node where panels of
    different impedance meet, needs both, and the region then counts as two media.
    """
    nodal = np.zeros(ids.max()+1, complex); nodal[interface['nodes']] = interface['robin_alpha']
    mask = np.asarray(interface['mask'])
    element = np.asarray(interface['robin_alpha_elements'])[mask, None]
    return bool(np.any(np.abs(element-nodal[ids[mask]]) > 1e-13*np.abs(element).max(initial=0)))


def _regional(oracle, ids, E, L):
    from ghost_backend.twod.formulations.combined_regions import couplings, _source_columns
    from ghost_backend.twod.formulations.regions import _inverse_beta
    mesh, layout, pol = oracle.mesh, oracle.layout, oracle.pol
    interfaces, dofs = layout['ifaces'], layout['dof_map']
    gammas = couplings(mesh, layout)
    identity, nn = np.arange(oracle.n), len(mesh.nodes)
    everything = ids, E, L
    media = []
    for rid, members in layout['region_ifaces'].items():
        props = layout['region_props'][rid]
        single, double = [], []
        base, trace_rows, split = [], [], False
        for mi in members:
            f = interfaces[mi]
            rm, rp, nodes = f['r_m'], f['r_p'], np.asarray(f['nodes'])
            mine = np.flatnonzero(f['mask'])        # its panels only: there may be many interfaces
            ids, E, L = (x[mine] for x in everything)
            one, zero = np.ones(ids.shape, complex), np.zeros(ids.shape, complex)

            def place(offset):
                full = np.full(nn, -1, int); full[nodes] = offset + np.arange(len(nodes))
                return full[ids]
            if rm < 0 or rp < 0:
                where = place(dofs[mi, 'plus' if rm < 0 else 'minus'][0])
                nodal = np.zeros(nn, complex); nodal[nodes] = f['robin_alpha']
                nodal = nodal[ids]
                element = f['robin_alpha_elements'][mine, None]*one
                pec = (np.abs(nodal) <= EPS) if pol == 'TM' else np.zeros(ids.shape, bool)
                # Decided alike for both polarizations: they share their media.
                split |= two_laws(f, everything[0])
                nodal = np.where(np.abs(nodal) > EPS, nodal, 0)
                base.append((where, E, L, np.where(pec, 1, element), np.where(pec, 0, one)))
                trace_rows.append((where, E, L, np.where(pec, 1, nodal), np.where(pec, 0, one)))
            else:
                flux, trace = place(dofs[mi, 'minus'][0]), place(dofs[mi, 'plus'][0])
                sign = 1 if rid == rm else -1
                beta = 1 if rid == rm else -_inverse_beta(layout, f, pol)
                both = [(trace, E, L, sign*one, zero), (flux, E, L, zero, beta*one)]
                base += both; trace_rows += both
            single.append((place(dofs[mi, 'minus' if rm == rid else 'plus'][0]), E, L, one, zero))
            if (mi, rid) in gammas:
                cc = _source_columns(layout, mi, rid, identity, nn)
                double.append((cc[ids], E, L, zero, gammas[mi, rid]*one))
        first = Medium(props['k'], bool(props['has_incident']))
        first.rows, first.cols = base, single + ([] if split else double)
        media.append(first.freeze(oracle.n))
        if split and double:
            second = Medium(props['k'], False, bool(props['has_incident']))
            second.rows, second.cols = trace_rows, double
            media.append(second.freeze(oracle.n))
    return media


def _contours(p0, p1):
    """Connected curve of every panel and half the diagonal of each curve's box."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    ends = np.concatenate([p0, p1])
    step = 1e-9*max(np.ptp(ends, axis=0).max(), 1e-300)
    node = np.unique(np.round(ends/step), axis=0, return_inverse=True)[1].ravel()
    first, last = np.split(node, 2)
    count = node.max()+1
    curve = connected_components(coo_matrix((np.ones(len(first)), (first, last)), shape=(count, count)), False)[1][first]
    low, high = np.full((curve.max()+1, 2), np.inf), np.full((curve.max()+1, 2), -np.inf)
    for x in (p0, p1):
        np.minimum.at(low, curve, x); np.maximum.at(high, curve, x)
    return curve, .5*np.hypot(*(high-low).T)


class Panels:
    """Gauss points of every straight panel and the basis weights on them."""
    def __init__(self, mesh, order):
        x, w = np.polynomial.legendre.leggauss(order)
        t = (x+1)/2
        p0 = np.asarray([e.p0 for e in mesh.elements], float)
        d = np.asarray([e.p1 for e in mesh.elements], float) - p0
        self.order = order
        self.xy = p0[:, None, :] + t[None, :, None]*d[:, None, :]          # element x gauss x 2
        self.normal = np.asarray([e.normal for e in mesh.elements], float)
        self.length = np.asarray([e.length for e in mesh.elements], float)
        self.p0, self.p1 = p0, p0+d
        self.contour, self.contour_radius = _contours(self.p0, self.p1)
        degree = len(mesh.elements[0].node_ids)-1
        self.weight = np.asarray(basis_values(t, degree), float).reshape(order, degree+1)*(w/2)[:, None]

    def moments(self, f, dofs):
        """(elements, A, B): fields at the elements' Gauss points -> functionals of ``dofs``.

        A row is ``A @ u + B @ du/dn`` with u stacked element by element.
        """
        count = f['ptr'][dofs+1]-f['ptr'][dofs]
        total = int(count.sum())
        if not total:
            return np.empty(0, int), None, None
        entry = np.repeat(f['ptr'][dofs]-np.r_[0, np.cumsum(count)[:-1]], count)+np.arange(total)
        elements, position = np.unique(f['elem'][entry], return_inverse=True)
        rows = np.repeat(np.arange(len(dofs)), count)
        w = self.weight[:, f['local'][entry]].T*self.length[f['elem'][entry], None]     # entry x gauss
        columns = position[:, None]*self.order+np.arange(self.order)
        out = []
        for value in (f['a'][entry], f['b'][entry]):
            if np.any(value != 0):
                m = np.zeros((len(dofs), len(elements)*self.order), complex)
                np.add.at(m, (rows[:, None], columns), w*value[:, None])
                out.append(m)
            else:
                out.append(None)
        return elements, out[0], out[1]
