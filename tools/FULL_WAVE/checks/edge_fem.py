"""Lowest-order tetrahedral Nedelec interior and a symmetric radiating boundary.

A validation driver for the tensor sphere cases. The interior tetrahedra
are a separate discretization, independent of the production voxel grid.
The exterior uses the production Galerkin quadrature in free space.
"""
from __future__ import annotations
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scipy.sparse import block_diag,coo_matrix
from scipy.sparse.linalg import splu

from fullwave.assembly import fluxes,Operator,waves
from fullwave.direct import contract
from fullwave.files import frame
from fullwave.topology import Mesh,edge_index,index,norm,orient,unit
from orchestration.checks.full_wave.bodies import ball_mesh,C0

EDGES = np.array([[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]])
FACES = np.array([[1,2,3],[0,3,2],[0,1,3],[0,2,1]])


def ball(level,radius,center):
    """Refine a star mesh. Bisect all six edges. Project only surface midpoints."""
    m = index(ball_mesh(1.,0))
    x = np.vstack([m.points,np.zeros(3)])
    cells = np.column_stack([m.faces,np.full(len(m.faces),len(x)-1)])
    for _ in range(level):
        edges,ids = np.unique(np.sort(cells[:,EDGES],axis=2).reshape(-1,2),
                              axis=0,return_inverse=True)
        u = x[edges].mean(1)
        outer = (norm(x[edges])>1.-1.e-13).all(1)
        u[outer] = unit(u[outer])
        mid = ids.reshape(-1,6)+len(x)
        x = np.vstack([x,u])
        # The four corner tetrahedra leave an octahedron. Its three
        # possible diagonals connect midpoints of opposite edges.
        a,b,c,d,e,f = mid.T
        inner = [np.column_stack(t) for t in [(cells[:,0],a,b,c),
                 (cells[:,1],a,d,e),(cells[:,2],b,d,f),(cells[:,3],c,e,f)]]
        lengths = norm(x[mid[:,:3]]-x[mid[:,::-1][:,:3]])
        pick = np.argmin(np.round(lengths,13),axis=1)
        order = np.array([[0,5,1,2,4,3],[1,4,0,2,5,3],[2,3,0,1,5,4]])
        i,j,*ring = np.take_along_axis(mid,order[pick],axis=1).T
        inner.extend(np.column_stack([i,j,ring[k-1],ring[k]]) for k in range(4))
        cells = np.concatenate(inner)
    return x*radius+center,cells


@dataclass
class Domain:
    boundary: Mesh
    flux: object
    cells: np.ndarray
    edges: np.ndarray
    dof: np.ndarray
    direction: np.ndarray
    volume: float

    @property
    def m(self):
        return self.flux.shape[1]


def domain(x,cells):
    """Number boundary edges first, orienting each as the positive RWG half."""
    faces,counts = np.unique(np.sort(cells[:,FACES].reshape(-1,3),axis=1),
                             return_counts=True,axis=0)
    if np.any(counts>2):
        raise ValueError('Nonmanifold tetrahedron faces')
    skin = faces[counts==1]
    m = Mesh(x,skin,np.zeros(len(skin),int))
    orient(m)
    flux,rim = fluxes(m)
    _,slots,beg = edge_index(m.faces)
    row,j = np.divmod(slots[beg[:-1]],3)
    tangent = m.faces[row,(j+1)%3]
    pairs = cells[:,EDGES]
    edges,loc = np.unique(np.sort(pairs,axis=2).reshape(-1,2),axis=0,return_inverse=True)
    # Both sets are sorted by the standard global endpoint number.
    ids = np.searchsorted(edges@np.array([len(x),1]),rim@np.array([len(x),1]))
    np.testing.assert_array_equal(edges[ids],rim)
    mask = np.ones(len(edges),bool)
    mask[ids] = False
    perm = np.r_[ids,np.flatnonzero(mask)]
    dof = np.argsort(perm)[loc.reshape(-1,6)]
    edges = edges[perm].copy()
    backwards = np.where(tangent!=rim[:,0])[0]
    edges[backwards] = edges[backwards,::-1]
    direction = np.where(edges[dof,0]==pairs[:,:,0],1.,-1.)
    v = x[cells]
    det = abs(np.linalg.det(v[:,1:]-v[:,:1]))
    if det.min()<1.e-13*m.size**3:
        raise ValueError('Degenerate tetrahedron')
    from fullwave.topology import signed_volume
    volume = det.sum()/6.
    if abs(signed_volume(m.triangles)-volume)>1.e-10*volume:
        raise ValueError('Interior and boundary volumes disagree')
    return Domain(m,flux,cells,edges,dof,direction,float(volume))


def shapes(dom):
    """Covariant edge shapes with unit tangential integral on the directed edge."""
    t = dom.boundary.points[dom.cells]
    B = t[:,1:]-t[:,:1]
    inv = np.linalg.inv(B).transpose(0,2,1)
    grad = np.concatenate([-inv.sum(1,keepdims=True),inv],axis=1)
    area = abs(np.linalg.det(B))/6.
    i,j = EDGES.T
    curl = 2.*np.cross(grad[:,i],grad[:,j])
    # The barycentric four-point rule is exact for the constant
    # material mass term. Reevaluate tensors at each physical point.
    h = 1./np.sqrt(5.)
    for q in np.eye(4)*h+(1.-h)/4.:
        x = q@t
        w = q[i,None]*grad[:,j]-q[j,None]*grad[:,i]
        yield x,area*.25,w,curl


def interior(dom,eps,mu,k):
    """Assemble curl-curl and electric mass in one sparse matrix."""
    ghz = k*C0/(2.e9*np.pi)
    local = np.zeros((len(dom.cells),6,6),complex)
    for x,weight,w,curl in shapes(dom):
        e = eps(x,ghz)
        u = np.linalg.inv(mu(x,ghz))
        local += curl@u@curl.transpose(0,2,1)-k*k*(w@e@w.transpose(0,2,1))
    local *= weight[:,None,None]*dom.direction[:,None,:]*dom.direction[:,:,None]
    n = len(dom.edges)
    return coo_matrix((local.ravel(),(np.repeat(dom.dof,6,axis=1).ravel(),
                                      np.tile(dom.dof,(1,6)).ravel())),shape=(n,n)).tocsc()


def rotation(dom):
    """C_ij = integral f_i . (n cross f_j) on the oriented boundary."""
    t = dom.boundary.triangles
    r = t.mean(1,keepdims=True)-t
    z = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    local = r@np.cross(z[:,None],r).transpose(0,2,1)/(2.*norm(z)[:,None,None]**2)
    indices = np.arange(t.shape[0]*3).reshape(-1,3)
    c = coo_matrix((local.ravel(),(np.repeat(indices,3,axis=1).ravel(),
                                    np.tile(indices,(1,3)).ravel())))
    return (dom.flux.T@c@dom.flux).toarray()


def exterior(dom,k,threads):
    """Jump terms have opposite signs in the two block rows."""
    trace = block_diag((dom.flux,dom.flux),format='csr')
    op = Operator(dom.boundary,trace,k,high=True,both=True)
    op.par[15] = 1.
    z = op.submatrix(np.arange(op.size),threads=threads)
    c = rotation(dom)
    z[:dom.m,dom.m:] += .5*c
    z[dom.m:,:dom.m] -= .5*c
    return z,trace[:3*len(dom.boundary.faces)],trace[3*len(dom.boundary.faces):]


def reduce(A,m,panel):
    """Static condensation with an independent check on the full equations."""
    lift = A[m:,:m]
    lower = A[:m,m:]
    factor = splu(A[m:,m:],permc_spec='MMD_AT_PLUS_A')
    schur = A[:m,:m].toarray()
    for lo in range(0,m,panel):
        sl = slice(lo,min(lo+panel,m))
        v = factor.solve(lift[:,sl].toarray(order='F'))
        schur[:,sl] -= lower@v
    return schur,factor


def incoming(x,k,frames):
    r,pol = frames
    phase = np.exp(1j*k*(x@r.T))
    def wave(basis):
        return np.einsum('cl,lji->cilj',phase,basis).reshape(len(x),3,-1)
    return wave(pol),wave(np.cross(pol,r[:,None]))


def contrast(dom,k,eps,mu,frames):
    """Weak material forcing for the scattered electric field formulation."""
    ghz = k*C0/(2.e9*np.pi)
    load = np.zeros((len(dom.edges),2*len(frames[0])),complex)
    for x,weight,w,curl in shapes(dom):
        E,h = incoming(x,k,frames)
        P = (eps(x,ghz)-np.eye(3))@E
        Q = (np.eye(3)-np.linalg.inv(mu(x,ghz)))@h
        local = 1j*k*(w@P)+(curl@Q)
        local *= (dom.direction*weight[:,None])[:,:,None]
        np.add.at(load,dom.dof,local)
    return load


def radiation(dom,k,eps,mu,e,r,pol,mono,frames=None):
    """Integrate the actual polarization currents throughout the tetrahedra."""
    ghz = k*C0/(2.e9*np.pi)
    edges = e[dom.dof]*dom.direction[:,:,None]
    out = np.zeros((len(r),2,2),complex)
    for x,weight,w,curl in shapes(dom):
        E = w.transpose(0,2,1)@edges
        B = (1j/k)*(curl.transpose(0,2,1)@edges)
        if frames is not None:
            Ei,hi = incoming(x,k,frames)
            E += Ei
            B += hi
        P = (eps(x,ghz)-np.eye(3))@E
        Q = (np.eye(3)-np.linalg.inv(mu(x,ghz)))@B
        transmit = np.concatenate([P,Q],axis=1)
        receive = np.concatenate([pol,-np.cross(pol,r[:,None])],axis=2)
        phase = np.exp(1j*k*(r@x.T))*weight
        if mono:
            transforms = np.einsum('lc,cilj->lij',phase,transmit.reshape(len(x),6,len(r),2))
        else:
            transforms = (phase@transmit.reshape(len(x),12)).reshape(len(r),6,2)
        out += receive@transforms
    return (k*k/(4.*np.pi)*out).reshape(-1,4)[:,[0,3,1,2]]


def run(dom,k,eps,mu,az,el,tx=None,*,threads=1,panel=64,condense=None):
    """Solve for physical J and boundary M = -n cross E without symmetry."""
    m = dom.m
    start = perf_counter()
    A = interior(dom,eps,mu,k)
    local = perf_counter()
    z,j,u = exterior(dom,k,threads)
    boundary = perf_counter()
    if condense is None:
        schur,factor = reduce(A,m,panel)
    else:
        factor = condense(dom,A)
        schur = factor.schur
        factor.schur = None
    condensed = perf_counter()
    r,pol = frame(az,el)
    w = waves(dom.boundary,j,k,r,pol,magnetic=u,threads=threads)[0]
    b = w if tx is None else waves(dom.boundary,j,k,*frame(*tx),magnetic=u,threads=threads)[0]
    matrix = z.copy(order='F')
    matrix[m:,m:] += (1j/k)*schur
    asym = np.linalg.norm(matrix-matrix.T)/np.linalg.norm(matrix)
    lu = lu_factor(matrix,overwrite_a=True,check_finite=False)
    factored = perf_counter()
    source = (r,pol) if tx is None else frame(*tx)
    load = contrast(dom,k,eps,mu,source)
    private = factor.solve(np.asfortranarray((-1j*k)*load[m:]))
    rhs = np.zeros_like(b)
    rhs[m:] = load[:m]-(1j/k)*(A[:m,m:]@private)
    x = lu_solve(lu,np.concatenate([b,rhs],axis=1),check_finite=False)
    out = (-1j*k/(4.*np.pi)*contract(w,x[:,:b.shape[1]],tx is None)).reshape(-1,4)[:,[0,3,1,2]]
    scat = (-1j*k/(4.*np.pi)*contract(w,x[:,b.shape[1]:],tx is None)).reshape(-1,4)[:,[0,3,1,2]]
    # Restore every tetrahedral edge including eliminated interior ones.
    e = np.vstack([x[m:],factor.solve(np.asfortranarray(-(A[m:,:m]@x[m:])))])
    e[m:,b.shape[1]:] += private
    residual = (1j/k)*(A@e)
    residual[:,b.shape[1]:] -= load
    top = z@x
    top[:,:b.shape[1]] -= b
    top[m:] += residual[:m]
    residual = np.vstack([top,residual[m:]])
    err = np.linalg.norm(residual,axis=0)/np.tile(np.linalg.norm(b,axis=0),2)
    if not np.isfinite(err).all() or err.max()>.0001:
        raise ValueError('Coupled finite-element residual failed')
    solved = perf_counter()
    volume = radiation(dom,k,eps,mu,e[:,:b.shape[1]],r,pol,tx is None)
    radiated = radiation(dom,k,eps,mu,e[:,b.shape[1]:],r,pol,tx is None,source)
    return dict(trace=out,volume=volume,scattered=scat,polarization=radiated),dict(
                    dof=len(dom.edges)+m,boundary=m,edges=len(dom.edges),tets=len(dom.cells),
                    volume=dom.volume,fill=int(factor.nnz),nonzeros=int(A.nnz),residual=float(err.max()),
                    asymmetry=float(asym),interior_s=local-start,boundary_s=boundary-local,
                    condense_s=condensed-boundary,factor_s=factored-condensed,solve_s=solved-factored,
                    volume_fields_s=perf_counter()-solved)
