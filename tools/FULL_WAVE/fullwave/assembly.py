"""Galerkin assembly in dimensionless material parameters and SI coordinates."""
from __future__ import annotations

import ctypes as ct
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from functools import lru_cache
import math

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix

from .native import library, I, P
from .topology import edge_index, check, normals, norm


def fluxes(mesh):
    """Map local opposite-vertex halves to independent current fluxes."""
    edges, order, off = edge_index(mesh.faces)
    count = np.diff(off)
    # Pair the first incident half with each of the others.
    active = np.ones(len(order), bool)
    active[off[:-1]] = False
    plus = np.repeat(order[off[:-1]], count-1)
    minus = order[active]
    if not len(plus):
        raise ValueError("Mesh is too coarse. No edge supports a surface current")
    n = len(plus)
    weights = np.r_[np.ones(n), -np.ones(n)]
    a = coo_matrix((weights, (np.r_[plus, minus], np.tile(np.arange(n), 2))),
                   shape=(mesh.faces.size, n)).tocsr()
    if np.any(np.diff(a.indptr[::3])==0):
        raise ValueError("An isolated triangle cannot carry any current. Refine the open sheet")
    return a, np.repeat(edges, count-1, axis=0)


@lru_cache(None)
def quadrature(name):
    """Gauss rules as barycentric coordinates followed by normalized weight."""
    def orbit(a, w):
        return [[*np.roll([1.-2*a, a, a], i), w] for i in range(3)]
    if name=='three':
        data = orbit(1/6, 1/3)
    elif name=='six':
        data = orbit(.445948490915965, .223381589678011)+orbit(.091576213509771, .109951743655322)
    elif name=='seven':
        data = [[1/3, 1/3, 1/3, .225]]+orbit(.470142064105115, .132394152788506)+orbit(.101286507323456, .125939180544827)
    elif name=='twelve':
        from itertools import permutations
        data = orbit(.063089014491502, .050844906370207)+orbit(.249286745170910, .116786275726379)
        data += [[*v, .082851075618374] for v in permutations((.310352451033785, .636502499121399, .053145049844816))]
    else:
        n = int(name)
        x, w = np.polynomial.legendre.leggauss(n)
        data = []
        for i, u in enumerate((x+1)/2):
            for j, v in enumerate((x+1)/2):
                height = u**2
                s = .5*(1-np.cos(np.pi*v))
                point = np.array([0., (1-height)*s, (1-height)*(1-s)])+height/3
                weight = w[i]*w[j]*np.pi*u*(1-height)*np.sin(np.pi*v)/6
                data.extend([[*np.roll(point, k), weight] for k in range(3)])
    rule = np.ascontiguousarray(data, float)
    rule[:, 3] /= rule[:, 3].sum()
    return rule


class _Map(ct.Structure):
    _fields_ = [('start', P), ('index', P), ('value', P)]

    def __init__(self, a):
        self.a = csr_matrix(a, dtype=np.float64)
        if self.a.indices.dtype!=np.int32 or self.a.indptr.dtype!=np.int32:
            raise ValueError("Too many current indices for the native kernel")
        super().__init__(self.a.indptr.ctypes.data, self.a.indices.ctypes.data, self.a.data.ctypes.data)


class _Rule(ct.Structure):
    _fields_ = [('n', I), ('data', P)]


def active_indices(mapping, nt):
    active = np.diff(mapping.indptr).reshape(-1, nt, 3).any(axis=(0, 2))
    return np.ascontiguousarray(np.flatnonzero(active), np.int32)


def _columns(a,nt,index):
    # For a small slice, identify active faces from the selected half
    # functions and avoid taking a dense difference over all row starts.
    part = a[:,index]
    return _Map(part),np.unique((part.indices//3)%nt).astype(np.int32,copy=False)


class _Window(_Map):
    def __init__(self,starts,indices,values):
        if (not starts.flags.c_contiguous or not indices.flags.c_contiguous or
                not values.flags.c_contiguous or starts.dtype!=np.int32 or
                indices.dtype!=np.int32 or values.dtype!=np.float64):
            raise ValueError('Native index windows need contiguous int32 and float64')
        self.storage = starts,indices,values
        ct.Structure.__init__(self,starts.ctypes.data,indices.ctypes.data,values.ctypes.data)


class _Lookup:
    """Sparse test map for a single source matrix with fixed geometry."""
    def __init__(self,a,nt):
        self.c = a.tocsc()
        self.nt = nt
        if self.c.indptr.dtype!=np.int32 or self.c.indices.dtype!=np.int32 or a.dtype!=float:
            raise ValueError('Expected a real int32-indexed current map')
        valence = np.diff(self.c.indptr)
        n = int(valence.max(initial=0))
        self.width = n if 0<n<=6 and np.all(valence==n) else None
        self.count = a.shape[0]
        if self.count not in (3*nt,6*nt):
            raise ValueError('Invalid mesh size')
        self.offset = np.arange(4,dtype=np.int32)
        self.last = None

    def window(self,index):
        c,nt = self.c,self.nt
        if self.width is not None:
            w = self.width
            ii = c.indices.reshape(-1,w)[index].ravel()
            v = c.data.reshape(-1,w)[index].ravel()
            order = np.argsort(ii,kind='stable')
            column = (order//w).astype(np.int32)
        else:
            a = c[:,index]
            ii,v = a.indices,a.data
            order = np.argsort(ii,kind='stable')
            column = np.repeat(np.arange(len(index),dtype=np.int32),np.diff(a.indptr))[order]
        ids = ii[order]
        if len(ids)>np.iinfo(np.int32).max:
            raise ValueError('Too many half edges for int32')
        # fw_assemble indexes r only at i=active[ii], rows 3i..3i+3,
        # and the same four starts displaced by 3*nt for M. Shared
        # endpoints of adjacent windows get identical values.
        faces = np.ascontiguousarray(np.unique((ids//3)%nt),dtype=np.int32)
        starts = np.zeros(self.count+1,dtype=np.int32)
        offsets = 3*faces[:,None]+self.offset
        starts[offsets] = ids.searchsorted(offsets)
        if self.count==6*nt:
            offsets += 3*nt
            starts[offsets] = ids.searchsorted(offsets)
        return _Window(starts,column,v[order]),faces

    def __call__(self,index,source):
        if not source:
            return self.window(index)
        state = self.last
        if state is None or not np.array_equal(state[0],index):
            self.last = state = index.copy(),_columns(self.c,self.nt,index)
        return state[1]


def _parallel(n, workers, block, stop, cancel, *, interruptible=False):
    if not n:
        return
    check(cancel)
    workers = max(1,min(int(workers),64,n))
    if workers==1 and cancel is None and n<=100 and not interruptible:
        block(0,n)
        return
    step = math.ceil(n/workers)
    with ThreadPoolExecutor(workers) as pool:
        pending = {pool.submit(block, i, min(i+step,n)) for i in range(0,n,step)}
        try:
            while pending:
                done, pending = wait(pending, timeout=.05, return_when=FIRST_COMPLETED)
                check(cancel)
                for job in done:
                    job.result()
        finally:
            stop.value = 1


def _orbit_columns(p,n):
    """Build signed, increasing column lists only for clustered orbits."""
    if n<16 or p.nnz<max(2*p.shape[1],128):
        return None
    sample = p.indices[:4096]
    if 16*np.count_nonzero(np.abs(np.diff(sample))>4)>len(sample):
        return None
    # Conversion to CSC enumerates source rows in their original order.
    # Input size checks in reduce_rows leave the top bit free for sign.
    by_column = p.tocsc()
    starts = np.ascontiguousarray(by_column.indptr,dtype=np.int32)
    packed = np.asarray(by_column.indices,dtype=np.int32) | ((by_column.data<0).astype(np.int32)<<31)
    return starts,packed


def reduce_rows(data, p, threads, cancel, out=None, dest=None):
    """Apply a signed lift on the right, optionally scattering result rows."""
    a = np.ascontiguousarray(data,complex)
    n,width = a.shape
    m,cols = p.shape
    if (width!=m or max(n,width,cols)>2**31-1 or p.format!='csr' or
            np.any(np.diff(p.indptr)>1) or np.iscomplexobj(p.data) or not np.all(np.abs(p.data)==1) or
            p.indices.min(initial=0)<0 or p.indices.max(initial=0)>=cols):
        raise ValueError("Expected a signed symmetry projection")
    if out is None:
        out = np.empty((n,cols),complex)
    if (out.dtype!=a.dtype or out.shape[1:]!=(cols,) or not out.flags.c_contiguous or
            not out.flags.writeable or np.shares_memory(a,out)):
        raise ValueError("Invalid projection destination")
    if dest is not None:
        dest = np.ascontiguousarray(dest, np.int32)
        pos = np.abs(dest[dest!=0].astype(np.int64))
        if dest.shape!=(n,) or np.max(pos,initial=0)>len(out) or len(np.unique(pos))!=len(pos):
            raise ValueError("Invalid projection row index")
    elif len(out)!=n:
        raise ValueError("Incorrect output size")
    stop,lib = I(0),library()
    grouped = _orbit_columns(p,n)
    if grouped is not None:
        starts,packed = grouped
    elif n>=16 and p.nnz>=128:
        active = np.arange(width,dtype=np.int32) if p.nnz==width else np.flatnonzero(np.diff(p.indptr))
        packed = np.asarray(active,dtype=np.int32) | ((p.data<0).astype(np.int32)<<31)
        columns = np.ascontiguousarray(p.indices,dtype=np.int32)
    else:
        packed = None
        lift = _Map(p)
    target = None if dest is None else dest.ctypes.data
    def block(i,j):
        if packed is None:
            rc = lib.fw_reduce(i,j,width,a.ctypes.data,target,ct.byref(lift),cols,
                               out.ctypes.data,ct.byref(stop))
        elif grouped is None:
            rc = lib.fw_forward(i,j,width,a.ctypes.data,target,columns.ctypes.data,packed.ctypes.data,
                                len(packed),cols,out.ctypes.data,ct.byref(stop))
        else:
            rc = lib.fw_grouped(i,j,width,a.ctypes.data,target,starts.ctypes.data,packed.ctypes.data,
                                cols,out.ctypes.data,ct.byref(stop))
        if rc:
            raise InterruptedError("Symmetry projection canceled")
    _parallel(n, threads if n*width>200_000 else 1, block, stop,cancel)
    return out


class Operator:
    """A single homogeneous Green function over a real half-function map."""
    def __init__(self, mesh, mapping, k0, *, share=0., high=False,
                 eps=1., mu=1., both=False, sheet=None, rules=None, damping=.25, dual_wall=False):
        self.t = np.ascontiguousarray(mesh.triangles, float)
        self.map = csr_matrix(mapping, dtype=float)
        self.nt = len(self.t)
        if self.map.shape[0] != (6 if both else 3)*self.nt:
            raise ValueError("Incorrect current-map length")
        if not 0<=share<=1 or not k0>0:
            raise ValueError("Invalid wave number or combined-field share")
        self.size = self.map.shape[1]
        self.k0, self.share, self.both = k0, share, both
        k = k0*np.sqrt(complex(eps*mu))
        if k.imag>0:
            k = -k
        if not np.isfinite(k) or k==0:
            raise ValueError("Zero or nonfinite propagation constant")
        h = norm(self.t-np.roll(self.t, 1, axis=1)).max()
        if abs(k)*h>3.5:
            raise ValueError("A panel is too long for near quadrature. Reduce the mesh spacing")
        self.par = np.array([k0, k.real, k.imag, eps.real, eps.imag, mu.real, mu.imag,
                             share, int(high), int(both), damping, 0., 384., 1., 1., 0.], dtype=float)
        if dual_wall:
            if not both or sheet is None:
                raise ValueError("The dual wall requires electric and magnetic currents")
            marker = getattr(library(),'fw_dual_wall',None)
            if marker is None or marker()!=2:
                raise RuntimeError("Restore the bundled library with dual wall support")
            self.par[9] = 2.
        if rules is None:
            if both:
                # Transmission involves near cancellation of large currents.
                rules = ('six','twelve',9,11) if high else ('three','six',6,8)
            else:
                rules = ('six','twelve',6,8) if high else ('three','six',4,6)
        # Up to eight simultaneous far pairs in passive media. The
        # baseline x86-64 entry point checks CPU and OS register support.
        self.par[11] = 4. if rules[0] in ('three','six') else 0.
        # For the fallback, reuse affine source moments for the common
        # lower-order lossy two-current rule.
        if both and k.imag<0 and not high:
            self.par[13] = 2.
        if len(rules)!=4:
            raise ValueError("Four integration rules are required")
        self._set_rules(rules)
        self.near_tolerance = None
        self.near_stats = np.zeros(9)
        self.sheet = None if sheet is None else np.ascontiguousarray(sheet, complex)
        if self.sheet is not None and self.sheet.shape != (self.nt,):
            raise ValueError("Expected one sheet impedance per triangle")
        self.cols = active_indices(self.map, self.nt)
        self.cm = _Map(self.map)
        self.selection = None
        self.native = library()
        self.dynamic_curl = False
        self.cache = True
        self._panels = None

    def _set_rules(self, rules):
        self._weights = [quadrature(q) for q in rules]
        self.rules = (_Rule*len(rules))(*[_Rule(len(q),q.ctypes.data) for q in self._weights])

    def control_near(self, tolerance):
        if not 1.e-8<=tolerance<=1.e-2:
            raise ValueError("Choose a near-pair tolerance between 1e-8 and 1e-2")
        self.near_tolerance = float(tolerance)
        self._set_rules(('six','twelve',6,8,5,7,10,14,20,28))
        self.par[8] = 1.  # tighter Taylor tail and larger near zone
        self.near_stats.fill(0.)

    def reciprocal(self):
        """Use the mean of both near integration orders in a symmetric formulation."""
        if self.share:
            raise ValueError("The combined-field test is not transpose symmetric")
        self.par[15] = 1.

    def near_report(self):
        _,count,fail,worst,a,b,n,splits,points = self.near_stats
        return dict(tolerance=self.near_tolerance,tests=int(count),unresolved=int(fail),
                    maximum_change=float(worst),pair=[int(a),int(b)],
                    largest_order=round(np.sqrt(n/3)),partitioned=int(splits),points=int(points))

    def _select(self, index, source):
        """Extract one signed half-function map and exactly its active faces."""
        if (self.selection is not None and isinstance(index,np.ndarray) and
                index.ndim==1 and index.dtype.kind in 'iu'):
            return self.selection(index,source)
        part = _Map(self.map[:, index])
        return part, active_indices(part.a, self.nt)

    def submatrix(self, rows, columns=None, *, threads=1, cancel=None):
        """Requested global row and column indices, one writer per row."""
        rows = np.asarray(rows, int)
        if self.size>=8192 and self.selection is None and columns is not None:
            # This is the repeated strip path. Retain a single source
            # restriction. Only immutable current maps can be cached.
            self.selection = _Lookup(self.map,self.nt)
        c, cols = self.cm, self.cols
        if columns is not None:
            c, cols = self._select(columns, True)
        width = c.a.shape[1]
        result = np.zeros((len(rows), width), complex)
        check(cancel)
        panels = None
        if self.cache:
            if self._panels is None:
                stride = self.native.fw_panels(0,None,None)
                storage = np.empty((self.nt,stride),np.uint8)
                self.native.fw_panels(self.nt,self.t.ctypes.data,storage.ctypes.data)
                self._panels = storage
            panels = self._panels.ctypes.data
        stop = I(0)
        check(cancel)
        records = []
        assemble = self.native.fw_assemble
        if self.dynamic_curl:
            if not self.both or self.sheet is not None or self.share:
                raise ValueError("The curl remainder requires both uncoated transmission currents")
            from .native import remainder_kernel
            assemble = remainder_kernel()
        def block(i, j):
            info = None
            if self.near_tolerance is not None:
                counts = np.zeros(9)
                counts[0] = self.near_tolerance
                records.append(counts)
                info = counts.ctypes.data
            r, tris = self._select(rows[i:j], False)
            status = assemble(self.nt, self.t.ctypes.data, len(tris), tris.ctypes.data,
                len(cols), cols.ctypes.data, ct.byref(r), ct.byref(c), width, result[i:j].ctypes.data,
                self.par.ctypes.data, self.rules, None if self.sheet is None else self.sheet.ctypes.data,
                ct.byref(stop),panels,info)
            if status<0:
                raise MemoryError("Panel assembly ran out of memory")
            if status>0:
                raise InterruptedError("Assembly canceled")
        if not len(rows) or not width:
            return result
        _parallel(len(rows),threads,block,stop,cancel,
                  interruptible=self.near_tolerance is not None or result.size>200000)
        for data in records:
            self.near_stats[1:3] += data[1:3]
            self.near_stats[7:] += data[7:]
            self.near_stats[6] = max(self.near_stats[6],data[6])
            if data[3]>self.near_stats[3]:
                self.near_stats[3:6] = data[3:6]
        if not np.isfinite(result).all():
            raise ValueError("Nonfinite integral. Check degenerate panels or overlaps")
        return result


def python_waves(mesh, a, k, r, pol, *, share=0., magnetic=None, cancel=None):
    """All incident projections and radiation tests for pairs of V,H vectors."""
    t = mesh.triangles
    rule = quadrature('twelve')
    points = rule[:, :3] @ t
    normal = normals(t)
    def local(moment, e):
        return np.einsum('taqi,qpi->taqp', moment, e, optimize=True).reshape(a.shape[0], -1)
    b = np.empty((a.shape[1], len(r)*2), complex)
    out = np.empty_like(b) if share or magnetic is not None else b
    step = max(1, min(64, 200000//len(t)))
    for start in range(0, len(r), step):
        check(cancel)
        sl = slice(start, start+step)
        dest = slice(2*start, 2*(start+step))
        q, e = r[sl], pol[sl]
        phase = np.exp(1j*k*(points@q.T))*rule[None, :, 3:4]
        m = np.einsum('tqr,tqd->trd', phase, points)
        moment = .5*(m[:, None]-phase.sum(1)[:, None, :, None]*t[:, :, None])
        electric = a.T @ local(moment, e)
        b[:, dest] = electric
        if share or magnetic is not None:
            h = np.cross(e, q[:, None])
            if share:
                rotated = np.cross(moment, normal[:, None, None])
                b[:, dest] = (1-share)*electric + share*(a.T @ local(rotated, h))
            if magnetic is not None:
                b[:, dest] -= magnetic.T @ local(moment, h)
            out[:, dest] = electric if magnetic is None else electric - magnetic.T @ local(moment, h)
    return b, out


def waves(mesh, a, k, r, pol, *, share=0., magnetic=None, cancel=None, threads=4):
    t = np.ascontiguousarray(mesh.triangles, float)
    r, pol = np.ascontiguousarray(r, float), np.ascontiguousarray(pol, float)
    if r.shape!=(len(r), 3) or pol.shape!=(len(r), 2, 3) or not len(r):
        raise ValueError("Expected one V,H frame per radar direction")
    if a.shape[0]!=3*len(t) or (magnetic is not None and a.shape!=magnetic.shape):
        raise ValueError("Incorrect projection map for the incident waves")
    n = a.shape[1]
    b = np.zeros((n, 2*len(r)), complex, order='F')
    w = np.zeros_like(b) if share else b
    data = quadrature('twelve')
    rule = _Rule(len(data), data.ctypes.data)
    emap = _Map(a)
    mmap = _Map(magnetic) if magnetic is not None else None
    stop = I(0)
    lib = library()
    def block(i, j):
        status = lib.fw_waves(len(t), t.ctypes.data, ct.byref(emap), None if mmap is None else ct.byref(mmap),
                              n, k, share, ct.byref(rule), i, j, r.ctypes.data, pol.ctypes.data,
                              b.ctypes.data, w.ctypes.data, ct.byref(stop))
        if status:
            raise InterruptedError("Excitation canceled")
    check(cancel)
    _parallel(len(r),threads,block,stop,cancel)
    return b, w
