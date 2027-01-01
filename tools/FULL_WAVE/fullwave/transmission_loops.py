"""Balanced low-frequency PMCHWT on closed, genus-zero regional skins.

Two integrations at the physical propagation constant return separate
vector, scalar, ordinary curl and static-free curl contributions. Every
loop has exactly zero divergence in every bordering region.
"""
from __future__ import annotations

from copy import copy
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.sparse import coo_matrix, csc_matrix, csr_matrix, eye, hstack
from scipy.sparse.csgraph import connected_components

from . import loop_tree
from .direct import factor_and_solve
from .topology import check, edge_index, norm


def check_skins(mesh, operator, cancel):
    """Require closed spheres topologically, independent of metric shape."""
    surfaces = 0
    for op in operator.ops:
        check(cancel)
        active = np.diff(op.map.indptr[:3*op.nt+1:3]) > 0
        faces = mesh.faces[active]
        if not len(faces):
            raise ValueError("Material region has no independent electric trace")
        edges, ordered, offsets = edge_index(faces)
        if np.any(np.diff(offsets)!=2):
            raise ValueError("Low-frequency transmission needs closed material boundaries")
        i,j = (ordered.reshape(-1,2)//3).T
        adjacency = csr_matrix((np.ones(len(i),bool),(i,j)),shape=(len(faces),)*2)
        pieces = connected_components(adjacency,directed=False,return_labels=False)
        # Each handle or pinched node decreases the Euler characteristic
        # from its maximum of two per edge-connected closed component.
        if len(np.unique(faces))-len(edges)+len(faces) != 2*pieces:
            raise ValueError("Low-frequency transmission cannot remove the static curl on a "
                             "material boundary with a handle or a pinched vertex")
        surfaces += pieces
    return int(surfaces)


def trace_map(operator, cancel):
    """Choose one incident region per face for integer divergence constraints.

    Other traces on the same triangle may have opposite sign. The output
    is only used to construct charge-free cycles. Always verify cycles
    separately in every actual regional trace, including buried ones.
    """
    op = operator.ops[0]
    shape = op.map.shape
    unseen = np.ones(2*op.nt, bool)
    selected = csr_matrix(shape)
    for op in operator.ops:
        check(cancel)
        active = unseen & (np.diff(op.map.indptr[::3])>0)
        selected += op.map.multiply(np.repeat(active,3)[:,None])
        unseen[active] = False
    selected.eliminate_zeros()
    cut = 3*op.nt
    j = np.unique(selected.indices[:selected.indptr[cut]])
    m = np.unique(selected.indices[selected.indptr[cut]:])
    if not (len(j) and len(m) and np.array_equal(np.r_[j,m],np.arange(operator.size))):
        raise ValueError("Expected independent electric and magnetic material currents")
    return selected[:cut,:len(j)].tocsr(), selected[cut:,len(j):].tocsr()


def independent(a, cancel):
    """Find pivot rows and columns on the small integer junction matrix."""
    pivots = {}
    columns = []
    for j in range(a.shape[1]):
        if j%128==0:
            check(cancel)
        sl = slice(a.indptr[j],a.indptr[j+1])
        v = {int(i):int(x) for i,x in zip(a.indices[sl],a.data[sl]) if x}
        for row, basis in pivots.items():
            q = v.get(row,0)
            if not q:
                continue
            for i,x in basis.items():
                w = v.get(i,0)-q*x
                if w:
                    v[i] = w
                else:
                    v.pop(i,None)
        if not v:
            continue
        p = next((i for i,x in v.items() if abs(x)==1),None)
        if p is None:
            raise ValueError("Cannot form unit charge pivots on this material junction")
        pivots[p] = {i:x*v[p] for i,x in v.items()}
        columns.append(j)
    return np.asarray(list(pivots),int), np.asarray(columns,int)


def coordinates(mapping, cancel):
    """A forest inside each patch plus independent fluxes on shared rims."""
    d = sum(mapping[i::3] for i in range(3)).tocsc()
    d.eliminate_zeros()
    count,n = d.shape
    if np.any(abs(d.data)!=1) or np.any(np.diff(d.indptr)<2):
        raise ValueError("Low-frequency material traces require balanced unit edge fluxes")
    length = np.diff(d.indptr)
    simple = (length==2) & (np.asarray(d.sum(axis=0)).ravel()==0)
    if simple.all():
        return loop_tree.cycles(mapping,cancel)
    inside, rim = np.flatnonzero(simple),np.flatnonzero(~simple)
    local = d[:,inside]
    pieces,labels = connected_components(local@local.T,directed=False)
    keep = loop_tree.forest(count,local.indices.reshape(-1,2),np.zeros(len(inside)),cancel)
    # Full-rank row selector. One dependent face per component before
    # admitting any junction fluxes. Restore only the independent sums.
    sums = csr_matrix((np.ones(count),(labels,np.arange(count))),shape=(pieces,count))
    net = (sums @ d[:,rim]).tocsc()
    piv, extra = independent(net,cancel)
    tree = np.r_[inside[keep],rim[extra]]
    rest = np.setdiff1d(np.arange(n),tree)
    roots = np.unique(labels,return_index=True)[1]
    used = np.ones(count,bool)
    used[roots] = False
    used[roots[piv]] = True
    if used.sum()!=len(tree) or not len(tree):
        raise ValueError("Cannot resolve independent charges at a material junction")
    # Solve for tree fluxes that cancel each free column. Round to the
    # integer basis and *verify* the full product, including omitted rows.
    from scipy.sparse.linalg import splu
    check(cancel)
    rows = d[used].tocsc()
    try:
        factor = splu(rows[:,tree].tocsc())
    except RuntimeError as exc:
        raise ValueError("Singular charge tree at a material junction") from exc
    blocks = []
    for first in range(0,len(rest),64):
        check(cancel)
        ids = rest[first:first+64]
        solution = np.rint(factor.solve(-rows[:,ids].toarray()))
        if not np.max(abs(solution),initial=0.)<=n:
            raise ValueError("Unstable flux routing at a material junction")
        i,j = np.nonzero(solution)
        blocks.append(coo_matrix((np.r_[solution[i,j],np.ones(len(ids))],
                      (np.r_[tree[i],ids],np.r_[j,np.arange(len(ids))])),shape=(n,len(ids))))
    loops = hstack(blocks,format='csc') if blocks else csc_matrix((n,0))
    if (d@loops).nnz:
        raise ValueError("Could not cancel every triangle charge at the junction")
    return loops,tree


@dataclass
class Basis:
    loops: csc_matrix
    tree: np.ndarray
    exterior: csr_matrix

    def detail(self):
        return dict(loops=self.loops.shape[1],tree=len(self.tree),cycle_entries=self.loops.nnz)


def bases(operator, electric, magnetic, cancel):
    j,m = trace_map(operator,cancel)
    ne = j.shape[1]
    a = Basis(*coordinates(j,cancel),electric[:,:ne].tocsr())
    b = Basis(*coordinates(m,cancel),magnetic[:,ne:].tocsr())
    for op in operator.ops:
        check(cancel)
        d = sum(op.map[i::3] for i in range(3))
        if (d[:,:ne]@a.loops).nnz or (d[:,ne:]@b.loops).nnz:
            raise ValueError("A material current loop carries charge on a regional boundary")
    return a,b


def integrated(operator,h,threads,cancel):
    """A₁ and A₂ share the physical wave number. Only A₂ drops the static curl."""
    if operator.load is not None:
        raise ValueError("The balanced transmission solve does not include local film loading")
    rows = np.arange(operator.size)

    def assemble(second):
        trial = copy(operator)
        trial.ops = []
        for op in operator.ops:
            t = copy(op)
            t.par = op.par.copy()
            t.par[0] = (2. if second else 1.)/h
            t.dynamic_curl = second
            trial.ops.append(t)
        return trial.submatrix(rows,threads=threads,cancel=cancel)
    return assemble(False),assemble(True)


def cross(out,total,dynamic,left,right,scale,cancel):
    """Only the loop-loop part may use the analytic curl remainder."""
    a,b = left.loops.shape[1],right.loops.shape[1]
    l,r = left.loops.T,right.loops.T
    for first in range(0,a,128):
        check(cancel)
        sl = slice(first,min(first+128,a))
        out[sl,:b] = (r@(l[sl]@dynamic).T).T/scale
        out[sl,b:] = (l[sl]@total)[:,right.tree]
    for first in range(0,len(left.tree),128):
        check(cancel)
        ids = left.tree[first:first+128]
        sl = slice(a+first,a+first+len(ids))
        out[sl,:b] = (r@total[ids].T).T
        out[sl,b:] = scale*total[np.ix_(ids,right.tree)]


def transform(whole,second,e,m,scale,cancel):
    """Apply the congruence without first forming large 1/(k h) terms."""
    cut = e.loops.shape[0]
    j,q = slice(None,cut),slice(cut,None)
    out = np.empty_like(whole,order='F')
    for sl,a in ((j,e),(q,m)):
        s,v = whole[sl,sl],second[sl,sl]
        # A₁ = V + S and A₂ = 2V + S/2 for either diagonal.
        for first in range(0,len(s),128):
            check(cancel)
            rows = slice(first,first+128)
            v[rows] *= 2.
            v[rows] -= s[rows]
            v[rows] /= 3.
            s[rows] -= v[rows]
        out[sl,sl] = loop_tree.transform(v,s,a.loops,a.tree,scale,cancel)
    cross(out[j,q],whole[j,q],second[j,q],e,m,scale,cancel)
    cross(out[q,j],whole[q,j],second[q,j],m,e,scale,cancel)
    if not np.isfinite(out).all():
        raise ValueError("Nonfinite balanced transmission system. Check material and length scales")
    return out


def solve(p,r,pol,transmitter,options,stats,probes,cancel,*,capture=None,subtract=None):
    """Use the same scaled basis for excitation, fields and optional powers."""
    start = perf_counter()
    mono = transmitter is None
    inc = (r,pol) if mono else transmitter
    t = p.mesh.triangles
    h = float(np.sqrt(norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).mean()))
    scale = p.k*h
    e,m = bases(p.operator,p.electric,p.magnetic,cancel)
    ne = e.loops.shape[0]
    info = p.diagnostics
    note = info['loop_tree']
    note.update(electric=e.detail(),magnetic=m.detail(),reference_m=h,scale=scale)
    stats.record('current_basis',start)
    start = perf_counter()
    a,b = integrated(p.operator,h,options.threads,cancel)
    stats.record('assembly',start)
    start = perf_counter()
    z = transform(a,b,e,m,scale,cancel)
    del a,b
    stats.record('change_basis',start)

    def waves(d,basis):
        def test(a,field):
            return loop_tree.projection(p.mesh,a.exterior,p.k,d,field,a.loops,a.tree,h,cancel)
        return np.vstack([test(e,basis),-test(m,np.cross(basis,d[:,None]))])

    start = perf_counter()
    from . import axis_cycle
    cycle = info.get('axis_cycle')
    frames = axis_cycle.Frames(inc,waves,p.k,len(z),cycle)
    rhs = frames.rhs
    stats.record('excitation',start)
    stats.incident_columns = rhs.shape[1]
    x = factor_and_solve(z,rhs,stats,cancel,'double')
    del z
    if not stats.residual<=1.e-8:
        raise ValueError("Low-frequency transmission residual exceeds 1e-8. Check gaps and material scales")
    start = perf_counter()
    factor = -1j*p.k*scale/(4*np.pi)
    result,initial = frames.response(r,pol,x,factor,paired=mono)
    if cycle:
        if capture is not None:
            capture['initial'] = initial
        elif subtract is not None:
            original = initial-subtract['initial']
            correction = subtract['field'][:,[0,2,3,1]].reshape(result.shape)
            axis_cycle.describe(original,result-correction,cycle,p.alerts)
        else:
            axis_cycle.describe(initial,result,cycle,p.alerts)
    stats.record('far_field',start)
    if probes is not None:
        probes.incident(*inc)
        physical = x[:,:frames.width]
        currents = np.vstack([loop_tree.physical(e.loops,e.tree,scale,physical[:ne]),
                              loop_tree.physical(m.loops,m.tree,scale,physical[ne:])])
        probes.observe(slice(0,len(inc[0])))(eye(len(x),format='csr'),currents)
        probes.finish()
        del currents
    if options.power_check:
        start = perf_counter()
        pair,phases = frames.first(x)
        if capture is not None:
            # The companion uses the same regional traces and tree.
            capture['scaled_pair'] = pair.copy()
            return result
        from .power import evaluate
        if subtract is not None:
            pair = pair-subtract['scaled_pair']

        def radiate(d,basis):
            return frames.response(d,basis,pair,factor,first=True)[0]

        scattered = evaluate(info['power_plan'],p.k,inc[0][0],inc[1][0],radiate,info,cancel)
        moments = loop_tree.dipoles(p.mesh,e.exterior,e.loops,e.tree,h,p.k,pair[:ne],scattered,
                                    phases=phases,dual=(m.exterior,m.loops,m.tree,pair[ne:]))
        info['dipole_check'] = moments
        loop_tree.check_power(info,p.alerts,moments)
        stats.record('power_check',start)
    return result
