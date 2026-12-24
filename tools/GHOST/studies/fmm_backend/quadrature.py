"""Element integrals from the study's own compiled quadrature (see ``quadrature.c``).

``Quadrature.near_rows`` returns what ``fmm.near_rows`` collects from GHOST's oracle: every
leaf's exact rows, for one polarization or a TE/TM pair. ``Quadrature.expansions`` forms the
matrices from a leaf's unknowns to its outgoing modes, and from incoming modes to its rows.
GHOST's oracle stays the reference: ``integrity.compare`` holds the finished operator
against it in every solve, and ``test_twod_fmm_study.py`` compares every coefficient.
``Quadrature(..., second=True)`` evaluates the same rows by other points and another
kernel table, which ``integrity.recheck`` compares with every stored coefficient.
"""
import ctypes as ct
from functools import lru_cache
import math

import numpy as np
from scipy import sparse, special

import native
from ghost_backend.compressed.regional_coefficients import PreparedOracle
from ghost_backend.twod.basis import coefficients, values
from ghost_backend.twod.formulations.combined_regions import _JUNCTION_GAUSS, fused_outputs
from ghost_backend.twod.operators import NODE_SNAP_TOLERANCE, _green_2d_array
from systems import media_of, pinned

TERMS, DEGREE, POINTS, SPAN = 18, 15, 24, 2
SWITCH = 2.                     # |k| r below which the logarithmic series replaces the table
DENSITY = 2.                    # intervals of the table per unit of |k| r
# The second evaluation of the near field: one more point, the elements of each pair swapped, and another table.
SECOND, SECOND_TABLE = dict(extra=1, swapped=1), dict(switch=1.6, density=2.7)
CUT = 40.                       # nepers after which a medium's coefficients are dropped, as in the far field

ELEMENTS = ('p0', 'p1', 'normal', 'length', 'polynomial', 'slope', 'nodes', 'weights', 'log_nodes', 'log_weights')
MEDIUM = np.dtype([(n, 'f8') for n in ('k_re', 'k_im', 'near', 'inverse', 'cut')]+[('intervals', 'i8'), ('table', 'i8')]
                  + [(n, 'f8', (TERMS, 2)) for n in 'abcd'])
ITEM = np.dtype([('function', 'i8'), ('row', 'i8'), ('weight', 'c16')])
REACH = np.dtype([(n, 'i8') for n in ('start', 'element', 'function', 'functions')]+[('items', 'i8', 8), ('item', 'i8', 8)])
JOB = np.dtype([(n, 'i8') for n in ('width', 'media', 'polarizations', 'tasks', *ELEMENTS,
                                    'medium', 'reach', 'task', 'target', 'stride')]+[('tolerance', 'f8'), ('extra', 'i8'), ('swapped', 'i8')])


class Unsupported(ValueError):
    """The compiled rules do not cover this mesh or formulation."""


MOMENTS = np.dtype([(n, 'i8') for n in ('tasks', 'stride', 'nodes', 'weights', 'task', 'order', 'center', 'scale', 'target')])


@lru_cache(None)
def _library():
    library = ct.CDLL(str(native.build(source='quadrature.c', entry='nearfield_fill')))
    p = ct.c_void_p
    for entry, count in ((library.nearfield_fill, 2), (library.expansions_fill, 3)):
        entry.argtypes, entry.restype = [p]*count, ct.c_int
    return library


@lru_cache(None)
def _rules():
    """Gauss rules on [0, 1] by order, for the weights 1 and -ln x."""
    x, w, y, v = np.zeros((4, POINTS+1, POINTS))
    for n in range(1, POINTS+1):
        nodes, weights = np.polynomial.legendre.leggauss(n)
        x[n, :n], w[n, :n] = (nodes+1)/2, weights/2
    # Lanczos on a finely graded discrete form of the weight (Golub and Welsch).
    fine, weight = np.polynomial.legendre.leggauss(40)
    left = .5**np.arange(60)
    s = (left[:, None]*(.5+(fine+1)/4)).ravel()
    m = (left[:, None]*weight/4).ravel()*-np.log(s)
    alpha, beta, basis = np.zeros(POINTS), np.zeros(POINTS), [np.sqrt(m/m.sum())]
    for i in range(POINTS):
        q = s*basis[-1]
        alpha[i] = q @ basis[-1]
        for _ in range(2):
            for b in basis:
                q = q-(q @ b)*b
        beta[i] = np.linalg.norm(q)
        basis.append(q/beta[i])
    for n in range(1, POINTS+1):
        nodes, vectors = np.linalg.eigh(np.diag(alpha[:n])+np.diag(beta[:n-1], 1)+np.diag(beta[:n-1], -1))
        y[n, :n], v[n, :n] = nodes, m.sum()*vectors[0]**2
    return x, w, y, v


def _series(k, near):
    """Coefficients in (r/near)^2 of a, b, c, d in G = a ln r + b and h/r = -1/(2 pi r^2) + c ln r + d."""
    m = np.arange(TERMS)
    factorial = special.factorial(m)
    q = (-k*k*near*near/4)**m
    harmonic = np.concatenate(([0.], np.cumsum(1/np.arange(1., TERMS))))
    start = .25j+(np.log(k/2)+np.euler_gamma)/(2*math.pi)
    j0, j1 = q/factorial**2, q/(factorial*special.factorial(m+1))
    a = j0/(2*math.pi)
    b = start*j0-harmonic*j0/(2*math.pi)
    psi = 2*(harmonic-np.euler_gamma)+1/(m+1)             # psi(m+1)+psi(m+2)
    c = k*k/(4*math.pi)*j1
    d = (.25j+np.log(k/2)/(2*math.pi))*k*k/2*j1-k*k/(8*math.pi)*psi*j1
    return [np.stack((v.real, v.imag), axis=-1) for v in (a, b, c, d)]


def _medium(k, reach, switch=SWITCH, density=DENSITY):
    """One MEDIUM record and its table of (G, h/r) up to ``reach`` metres."""
    k, size = complex(k), abs(k)
    record = np.zeros((), MEDIUM)
    record['k_re'], record['k_im'], record['near'], record['inverse'] = k.real, k.imag, switch/size, density*size
    record['cut'] = CUT/-k.imag if k.imag < 0 else np.inf
    record['intervals'] = count = max(int(density*switch), int(density*size*min(reach, 1.1*record['cut'])))+2
    for name, value in zip('abcd', _series(k, switch/size)):
        record[name] = value
    first = int(density*switch)                            # intervals before the switch are never read
    nodes = np.cos(math.pi*(np.arange(DEGREE+1)+.5)/(DEGREE+1))
    r = (np.arange(first, count)[:, None]+(1+nodes)*SPAN/2)/(density*size)
    values = np.stack((.25j*special.hankel2(0, k*r), .25j*k*special.hankel2(1, k*r)/r), axis=-1)
    fit = np.linalg.solve(np.vander(nodes, increasing=True), np.moveaxis(values, 0, -1).reshape(DEGREE+1, -1))
    fit = np.moveaxis(fit.reshape(DEGREE+1, 2, -1), 2, 0)
    table = np.zeros((count, DEGREE+1, 4))
    table[first:, :, 0::2], table[first:, :, 1::2] = fit.real, fit.imag
    return record, table


def _segment_greens(elements, point, k, degree, second=False):
    """int G(point, y) dphi/ds dy over every element: ``combined_regions._segment_green`` for all of them at once.

    An element two lengths away and short against the wavelength needs 8 points in place of 32.
    ``second`` uses other points, except on an element that touches the point. There GHOST's kernel
    takes 1e-12 m for any smaller distance, so other points would differ by up to 1e-6.
    """
    p0, p1 = (np.array([getattr(e, n) for e in elements], float) for n in ('p0', 'p1'))
    edge, length = p1-p0, np.linalg.norm(p1-p0, axis=1)
    s = np.clip(np.einsum('ij,ij->i', point-p0, edge)/np.maximum(length**2, 1e-300), 0, 1)
    distance = np.linalg.norm(p0+s[:, None]*edge-point, axis=1)
    at_start, at_end = (np.linalg.norm(p-point, axis=1) <= 4*NODE_SNAP_TOLERANCE for p in (p0, p1))
    pieces = np.clip(np.ceil(2*length/np.maximum(distance, 1e-300)), 1, 64).astype(int)
    pieces[(distance >= 2*length) & (abs(k)*length <= 1)] = 0
    pieces[at_end], pieces[at_start] = -2, -1
    result = np.empty((len(elements), degree+1), complex)
    for group in np.unique(pieces):
        count, ids = group, np.flatnonzero(pieces == group)
        rule = _JUNCTION_GAUSS if count else np.polynomial.legendre.leggauss(8+second)
        x, w = (rule[0]+1)/2, rule[1]/2
        if count < 0:                       # the logarithm at an end is removed by t = u^4
            t, w = x**4 if count == -1 else 1-x**4, w*4*x**3
        else:
            count = max(count, 1)+(second and count > 0)
            t, w = ((np.arange(count)[:, None]+x)/count).ravel(), np.tile(w/count, count)
        shape = values(t, degree, derivative=True)
        for part in np.array_split(ids, len(ids)//20000+1):
            r = np.linalg.norm(p0[part, None]+t[:, None]*edge[part, None]-point, axis=2)
            result[part] = (w*_green_2d_array(k, r.ravel()).reshape(r.shape)) @ shape
    return result


def prepare_junctions(layouts, mesh, second=False):
    """Fill GHOST's own cache of junction integrals, which it otherwise builds one element at a time."""
    known = {}
    for layout in layouts:
        cache = layout.setdefault('combined_junction_green', {})
        for rid, junctions in layout.get('combined_junctions', {}).items():
            k = layout['region_props'][rid]['k']
            for mi in layout['region_ifaces'][rid]:
                elements = [mesh.elements[e] for e in layout['ifaces'][mi]['eids']]
                degree = len(elements[0].node_ids)-1
                for index, junction in enumerate(junctions):
                    point = np.asarray(junction['point'], float)
                    key = complex(k), mi, *point
                    if key not in known:
                        known[key] = _segment_greens(elements, point, k, degree, second)
                    # dphi/ds of the second hat function is 1/length: GHOST keeps that one value for P1
                    cache.setdefault((rid, mi, index), known[key] if degree > 1 else known[key][:, 1])


class _Recorder:
    """Stands in for the matrix that ``fused_outputs`` adds its local terms to, and keeps them sparse."""
    def __init__(self):
        self.parts = []

    def __array_ufunc__(self, ufunc, method, target, index, values):
        if ufunc is not np.add or method != 'at' or target is not self:
            return NotImplemented
        self.parts.append([np.broadcast_to(a, np.shape(index[0])).ravel() for a in (*index, values)])


def local_terms(oracle, layout=None):
    """The part that needs no double integral: jumps, and end terms of W at junctions."""
    if isinstance(oracle, PreparedOracle):
        recorder = _Recorder()
        fused_outputs(recorder, oracle.mesh, oracle.layout if layout is None else layout)
        if not recorder.parts:
            return oracle.jumps
        rows, columns, values = (np.concatenate(p) for p in zip(*recorder.parts))
        return (oracle.jumps+sparse.coo_matrix((values, (rows, columns)), oracle.jumps.shape)).tocsr()
    kind, mass = getattr(oracle, 'kind', None), oracle.mass
    if kind == 'dielectric':
        half = .5*mass
        return sparse.bmat([[half, None], [.5j*oracle.k0*mass, oracle.factor*half]]).tocsr()
    if kind == 'robin':
        return (sparse.diags(np.where(oracle.pec_nodes, 0., -.5)) @ mass).tocsr().astype(complex)
    if kind == 'thin':
        return mass.tocsr().astype(complex)
    if kind == 'sheet':
        return _pin(-oracle.weighted, pinned(oracle))
    if kind == 'sheet_dielectric':
        mixed = oracle.mixed
        solid, body = sparse.diags((mixed.region >= 0).astype(float)), mixed.body
        jump, ratio = .5*(mass @ solid), np.array([c[2] for c in mixed.components])[mixed.region[body]]
        # A sheet has one equation: its trace in TM, its flux in TE. On a body the flux rows come second.
        top = sparse.diags(np.where(mixed.derivative[:mixed.nn], mixed.eta, 1.)) @ jump-mixed.sheet_mass
        blocks = [[top, None], [mixed.eta*jump[body]-mixed.sheet_mass[body], sparse.diags(.5*ratio) @ mass[body][:, body]]]
        scaled = sparse.diags(mixed.row_scale) @ sparse.bmat(blocks) @ sparse.diags(mixed.col_scale)
        return _pin(scaled, pinned(oracle), mixed.row_scale*mixed.col_scale)
    raise Unsupported(type(oracle).__name__)


def _pin(matrix, fixed, size=None):
    """The rows and columns ``fixed`` replaced by those of the identity (times ``size``)."""
    mark = np.isin(np.arange(matrix.shape[0]), fixed)
    keep = sparse.diags(np.where(mark, 0., 1.))
    return (keep @ matrix @ keep+sparse.diags(np.where(mark, 1. if size is None else size, 0.))).tocsr().astype(complex)


def _functions(maps):
    """Number the (element, basis) rows; equal rows of every map are one function. Returns (number, a row of each)."""
    joined = sparse.hstack(maps, format='csr')
    joined.sum_duplicates()
    rng = np.random.default_rng(0)
    mark = joined @ (rng.random(joined.shape[1])+1j*rng.random(joined.shape[1]))
    _, sample, number = np.unique(mark, return_index=True, return_inverse=True)
    if (joined-joined[sample[number]]).nnz:
        raise Unsupported('Two basis functions could not be told apart.')
    number[np.diff(joined.indptr) == 0] = -1
    return number, sample


def _reach(maps, position, leaf_of, start, width, keep):
    """One REACH record for the maps of a medium, ordered (polarization, trace flux charge dipole)."""
    leaves, record = len(start), np.zeros((), REACH)
    number, sample = _functions(maps)
    count = len(sample)
    found = []
    for m in maps:
        at = m[sample].tocoo()
        rows = position[at.col]
        kept = number[sample[at.row]] >= 0
        found.append((leaf_of[rows][kept], at.row[kept], rows[kept], at.data[kept]))
    pairs = np.unique(np.concatenate([leaf*count+f for leaf, f, _, _ in found]))       # functions of each leaf
    leaf, function = pairs//count, pairs % count
    first = np.searchsorted(leaf, np.arange(leaves+1))
    # Every element whose functions reach the leaf, with their places in the leaf's list.
    rows = np.flatnonzero(number >= 0)
    by_function = sparse.csr_matrix((np.ones(len(rows)), (number[rows], rows)), (count, len(number)))
    repeat = np.diff(by_function.indptr)[function]
    source = by_function[function].tocoo()
    slots, slot = np.unique(leaf[source.row]*(len(number)//width)+source.col//width, return_inverse=True)
    place = np.full((len(slots), width), -1, 'i8')
    place[slot, source.col % width] = source.row-first[leaf[source.row]]
    assert repeat.sum() == len(source.row)
    arrays = [np.searchsorted(slots//(len(number)//width), np.arange(leaves+1)), slots % (len(number)//width),
              place, np.diff(first)]
    for name, a in zip(('start', 'element', 'function', 'functions'), arrays):
        record[name] = a.ctypes.data
    for i, (l, f, row, weight) in enumerate(found):
        items = np.zeros(len(l), ITEM)
        items['function'] = np.searchsorted(pairs, l*count+f)-first[l]
        items['row'], items['weight'] = row-start[l], weight
        order = np.lexsort((items['row'], l))
        pointer = np.searchsorted(l[order], np.arange(leaves+1))
        items = items[order]
        record['items'][i], record['item'][i] = pointer.ctypes.data, items.ctypes.data
        arrays += [pointer, items]
    keep += arrays
    return record


def _address(record, **arrays):
    for name, a in arrays.items():
        record[name] = a.ctypes.data
    return record


def _run(pool, entry, *records):
    """Enter the C function on every thread; they share a task counter."""
    counter = np.zeros(1, 'i8')
    call = lambda _=0: entry(*(r.ctypes.data for r in records), counter.ctypes.data)
    failed = list(pool.executor.map(call, range(pool.workers))) if pool.executor else [call()]
    if 2 in failed:
        raise MemoryError('The compiled quadrature could not allocate its workspace.')
    if any(failed):
        raise Unsupported('An element pair has no applicable quadrature rule.')


def _slabs(shapes, count):
    """``count`` lists of zeroed matrices, each list in one allocation: many small ones cost more than the quadrature."""
    ends = np.cumsum([0]+[rows*columns for rows, columns in shapes])
    slabs = [np.zeros(ends[-1], complex) for _ in range(count)]
    return [[s[i:i+rows*columns].reshape(rows, columns) for (rows, columns), i in zip(shapes, ends)] for s in slabs]


class Quadrature:
    """The elements of a mesh, and which unknowns of which leaf each of them serves.

    With ``second`` nothing but GHOST's oracle is shared with an earlier object, and the
    integrals use other points (all but some at junctions, see ``_segment_greens``).
    """
    def __init__(self, oracle, tree, second=False):
        self.second = second
        self.oracles = getattr(oracle, 'oracles', (oracle,))
        self.tree, self.n = tree, oracle.n
        mesh = self.oracles[0].mesh
        try:
            self.media = [media_of(o) for o in self.oracles]
        except NotImplementedError as error:
            raise Unsupported(str(error))
        first = self.media[0]
        if any(len(m) != len(first) or any(a.k != b.k for a, b in zip(m, first)) for m in self.media):
            raise Unsupported('The polarizations do not share their media.')
        self.leaves = np.array(sorted(tree.near, key=lambda a: tree.start[a]))
        self.index = {int(a): i for i, a in enumerate(self.leaves)}
        self.start, self.stop = tree.start[self.leaves], tree.stop[self.leaves]
        leaf_of, position = np.repeat(np.arange(len(self.leaves)), self.stop-self.start), np.empty(self.n, int)
        position[tree.order] = np.arange(self.n)
        self.width = width = len(mesh.elements[0].node_ids)
        self.keep, self.local = [], None
        self.reach = np.stack([_reach([getattr(m[i], side) for m in self.media for side in ('trace', 'flux', 'charge', 'dipole')],
                                      position, leaf_of, self.start, width, self.keep) for i in range(len(first))])
        # Whether each leaf has rows (columns) in a medium: medium x polarization x (test, source) x leaf
        self.present = np.zeros((len(first), len(self.oracles), 2, len(self.leaves)), bool)
        for i, medium in enumerate(zip(*self.media)):
            for q, m in enumerate(medium):
                for side, pair in enumerate(((m.trace, m.flux), (m.charge, m.dipole))):
                    for a in pair:
                        self.present[i, q, side, leaf_of[position[np.unique(a.indices[a.data != 0])]]] = True
        power = coefficients(width-1).T
        slope = np.zeros_like(power)
        slope[:, :-1] = power[:, 1:]*np.arange(1, width)
        elements = [np.array([getattr(e, k) for e in mesh.elements], float) for k in ('p0', 'p1', 'normal', 'length')]
        self.longest = float(elements[-1].max())
        data = dict(zip(ELEMENTS, [*elements, np.ascontiguousarray(power), np.ascontiguousarray(slope), *_rules()]))
        self.keep.append(data)
        self.job = _address(np.zeros((), JOB), reach=self.reach, **data)
        self.job['width'], self.job['media'], self.job['polarizations'] = width, len(first), len(self.oracles)

    def _tables(self, distance):
        records, tables = zip(*(_medium(m.k, distance, **SECOND_TABLE if self.second else {}) for m in self.media[0]))
        for record, table in zip(records, tables):
            record['table'] = table.ctypes.data
        return np.stack(records), tables

    def _local(self):
        """``local_terms`` of every polarization, in tree order."""
        oracles, layouts = self.oracles, [None]*len(self.oracles)
        if all(isinstance(o, PreparedOracle) for o in oracles):
            layouts = [dict(o.layout, combined_junction_green={}, combined_sparse_mass={}) if self.second else o.layout
                       for o in oracles]
            prepare_junctions(layouts, oracles[0].mesh, self.second)
        order = self.tree.order
        return [local_terms(o, layout)[order, :][:, order].tocsr() for o, layout in zip(oracles, layouts)]

    def near_rows(self, pool, stamp=lambda block: block, tolerance=1e-14, leaves=None):
        """[(leaf, column ranges, one block per polarization)], like ``fmm.near_rows``, or only those of ``leaves``."""
        tree, index, count = self.tree, self.index, len(self.oracles)
        # Each leaf's near columns, merged where they adjoin.
        result, offsets = [], {}
        for a in tree.near if leaves is None else leaves:
            merged, column = [], 0
            for b in sorted(tree.near[a], key=lambda b: tree.start[b]):
                s, e = int(tree.start[b]), int(tree.stop[b])
                offsets[index[int(a)], index[int(b)]] = len(result), column
                column += e-s
                if merged and merged[-1][1] == s:
                    merged[-1][1] = e
                else:
                    merged.append([s, e])
            result.append((a, merged, (int(tree.stop[a]-tree.start[a]), column)))
        slabs = _slabs([shape for _, _, shape in result], count)
        result = [(a, merged, [s[i] for s in slabs]) for i, (a, merged, _) in enumerate(result)]
        size = self.stop-self.start
        tasks = sorted({(min(p), max(p)) for p in offsets}, key=lambda p: -size[p[0]]*size[p[1]])
        target, stride = np.zeros((2, len(tasks), 2, 2), 'i8')
        for i, (a, b) in enumerate(tasks):
            for side, pair in enumerate(((a, b), (b, a))):
                if pair in offsets:
                    row, column = offsets[pair]
                    for q, block in enumerate(result[row][2]):
                        target[i, q, side] = block.ctypes.data+16*column
                        stride[i, q, side] = block.shape[1]
        pairs = np.array(tasks, 'i8').reshape(-1, 2)
        center, radius = tree.center[self.leaves], tree.disc[self.leaves]
        far = (np.linalg.norm(center[pairs[:, 0]]-center[pairs[:, 1]], axis=1)+radius[pairs].sum(1)).max()+2*self.longest
        medium, tables = self._tables(far)
        job = _address(self.job.copy(), medium=medium, task=pairs, target=target, stride=stride)
        job['tasks'], job['tolerance'] = len(tasks), -math.log(tolerance)
        if self.second:
            job['extra'], job['swapped'] = SECOND['extra'], SECOND['swapped']
        _run(pool, _library().nearfield_fill, job)

        if self.local is None:
            self.local = self._local()
        ordered = self.local

        def finish(item):
            a, merged, blocks = item
            for block, extra in zip(blocks, ordered):
                rows, column = extra[tree.start[a]:tree.stop[a]].tocsc(), 0
                for s, e in merged:
                    part = rows[:, s:e].tocoo()
                    block[part.row, column+part.col] += part.data
                    column += e-s
            return a, merged, [stamp(block) for block in blocks]
        return pool.map(finish, result)

    def expansions(self, pool, requests):
        """requests: (leaf, medium, points per element, center, (test, source) order or -1, (test, source) scales).

        Returns one [test, source] pair of matrices per request and polarization, None where a side has no unknowns.
        """
        polarizations, count = len(self.oracles), len(requests)
        shapes, places = [[] for _ in range(polarizations)], [[] for _ in range(polarizations)]
        task, order, center = np.empty((count, 4), 'i8'), np.empty((count, 2), 'i8'), np.empty((count, 2))
        scale, target = np.zeros((count, 2), 'i8'), np.zeros((count, 2, 2), 'i8')
        for i, (leaf, medium, points, middle, orders, scales) in enumerate(requests):
            at = self.index[int(leaf)]
            columns = int(self.stop[at]-self.start[at])
            task[i], order[i], center[i] = (at, medium, points, columns), orders, middle
            for side, (p, s) in enumerate(zip(orders, scales)):
                if p >= 0:
                    scale[i, side] = s.ctypes.data
                    for q in range(polarizations):
                        if self.present[medium, q, side, at]:
                            shapes[q].append((2*p+1, columns)); places[q].append((i, side))
        result = [[[None, None] for _ in range(polarizations)] for _ in range(count)]
        for q in range(polarizations):
            for (i, side), matrix in zip(places[q], _slabs(shapes[q], 1)[0]):
                result[i][q][side] = matrix
                target[i, q, side] = matrix.ctypes.data
        most = max(points for _, _, points, *_ in requests)
        nodes, weights = np.zeros((2, most+1, most))
        for n in range(1, most+1):
            x, w = np.polynomial.legendre.leggauss(n)
            nodes[n, :n], weights[n, :n] = (x+1)/2, w/2
        medium = np.zeros(len(self.media[0]), MEDIUM)
        medium['k_re'], medium['k_im'] = [m.k.real for m in self.media[0]], [m.k.imag for m in self.media[0]]
        job = _address(self.job.copy(), medium=medium)
        moments = _address(np.zeros((), MOMENTS), nodes=nodes, weights=weights, task=task, order=order,
                           center=center, scale=scale, target=target)
        moments['tasks'], moments['stride'] = count, most
        _run(pool, _library().expansions_fill, job, moments)
        return result
