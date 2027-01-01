"""Separate changes in the current space from changes in the geometry.

Split each flat triangle without moving its boundary. Represent every original
RWG exactly on the children. Complete that space by interior fluxes and (for
midpoint subdivision) zero-net-flux differences along the old edges.
"""
from __future__ import annotations
from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix,csr_matrix,hstack,eye,kron
from scipy.linalg import lu_factor,lu_solve

from fullwave.assembly import fluxes
from fullwave.direct import contract
from fullwave.topology import edge_index,Mesh


@dataclass
class Nested:
    mesh: Mesh
    mapping: csr_matrix
    old: int
    bubbles: int
    children: int


def nested(mesh,style='red'):
    """Embed old, three internal and optional edge difference spaces."""
    current,_ = fluxes(mesh)
    f = mesh.faces
    nt = len(f)
    unit = np.eye(3)
    I = np.arange(3)
    if style=='star':
        # Child i keeps the opposite edge and moves just vertex i to c.
        vertices = np.vstack([mesh.points,mesh.triangles.mean(axis=1)])
        faces = np.broadcast_to(f[:,None],(nt,3,3)).copy()
        faces[:,I,I] = (len(mesh.points)+np.arange(nt))[:,None]
        bary = np.broadcast_to(unit,(3,3,3)).copy()
        bary[I,I] = 1./3.
        j,k = (I+1)%3,(I+2)%3
        pos,neg = 3*j+k,3*k+j
    elif style=='red':
        # Three corner triangles and the triangle of all midpoints.
        edges,order,bounds = edge_index(f)
        ids = np.empty(f.size,dtype=int)
        ids[order] = np.repeat(np.arange(len(edges)),np.diff(bounds))
        mids = len(mesh.points)+ids.reshape(nt,3)
        vertices = np.vstack([mesh.points,mesh.points[edges].mean(axis=1)])
        pattern = np.array([[0,5,4],[5,1,3],[4,3,2],[3,4,5]])
        faces = np.column_stack([f,mids])[:,pattern]
        bary = np.vstack([unit,.5*(1.-unit)])[pattern]
        pos,neg = 4*I,9+I
    else:
        raise ValueError('Choose star or red subdivision')
    k = len(bary)
    fine = Mesh(vertices,faces.reshape(-1,3),np.repeat(mesh.block,k))
    # The outward flux of the unit RT0 half function associated with i
    # across child edge a->b is det([e_i,a,b]) in parent coordinates.
    signed = np.cross(bary[:,(I+1)%3],bary[:,(I+2)%3]).reshape(3*k,3)
    embed = kron(eye(nt,format='csr'),csr_matrix(signed),format='csr')@current
    # Each new interior edge has two oppositely signed half functions.
    local = np.zeros((3*k,3))
    local[pos,I],local[neg,I] = 1.,-1.
    interior = kron(eye(nt,format='csr'),csr_matrix(local),format='csr')
    columns = [embed,interior]
    if style=='red':
        # The two subedges receive opposite fluxes using the same vertex
        # order on every incident face, including nonmanifold junctions.
        side = np.tile(I,nt)
        parent = np.repeat(np.arange(nt),3)
        j,l = (side+1)%3,(side+2)%3
        val = np.where(f[parent,j]<f[parent,l],1.,-1.)
        a = 12*parent+3*j+side
        b = 12*parent+3*l+side
        split = coo_matrix((np.r_[val,-val],(np.r_[a,b],np.tile(np.arange(len(a)),2))),
                           shape=(12*nt,3*nt)).tocsr()
        columns.append(split@current)
    mapping = hstack(columns,format='csr')
    mapping.eliminate_zeros()
    return Nested(fine,mapping,current.shape[1],3*nt,k)


def field(w,x,k):
    value = (-1j*k/(4*np.pi))*contract(w,x)
    return value[:,[0,1,0,1],[0,1,1,0]]


def bubble_inverse(d,b,count):
    """Block diagonal, with one three-by-three block per original face."""
    ids = np.arange(count).reshape(-1,3)
    diag = d[ids[:,:,None],ids[:,None,:]]
    result = np.empty_like(b)
    result[:count] = np.linalg.solve(diag,b[ids]).reshape(count,-1)
    if len(b)>count:
        result[count:] = b[count:]/d.diagonal()[count:,None]
    if not np.isfinite(result).all():
        raise ValueError('Singular local equation')
    return result


def trials(z,b,w,n,interior,k):
    """Compare local corrections to the full Schur complement.

    Columns b and w include both transmitters for each look. Use the
    bilinear transpose even for CFIE. No conjugation in the reaction.
    """
    a,e,c,d = z[:n,:n],z[:n,n:],z[n:,:n],z[n:,n:]
    lu = lu_factor(a,check_finite=False)
    x = lu_solve(lu,b[:n],check_finite=False)
    out = dict(coarse=field(w[:n],x,k))
    primal = b[n:]-c@x
    y = lu_solve(lu,w[:n],trans=1,check_finite=False)
    dual = w[n:]-e.T@y
    out['local'] = out['coarse']+field(dual,bubble_inverse(d,primal,interior),k)
    # Include the coupling of all new functions while holding the
    # original solution fixed in this first correction.
    du = lu_solve(lu_factor(d,check_finite=False),primal,check_finite=False)
    out['coupled'] = out['coarse']+field(dual,du,k)
    # Eliminate the old unknowns. Check both primal equations again
    # as well as the independent bilinear field expression.
    lift = lu_solve(lu,e,check_finite=False)
    schur = d-c@lift
    local = bubble_inverse(schur,primal,interior)
    out['diagonal'] = out['coarse']+field(dual,local,k)
    du = lu_solve(lu_factor(schur,overwrite_a=True,check_finite=False),primal,check_finite=False)
    xx = np.vstack([x-lift@du,du])
    out['full'] = field(w,xx,k)
    alt = out['coarse']+field(dual,du,k)
    norm = np.linalg.norm(b,axis=0)
    residual = float(np.max(np.linalg.norm(z@xx-b,axis=0)/np.maximum(norm,norm.max()*1.e-13)))
    reaction = float(abs(alt-out['full']).max()/max(1.e-100,abs(out['full']).max()))
    if not (residual<1.e-7 and reaction<1.e-9):
        raise ValueError('Nested solve failed its residual or duality check')
    return out,dict(residual=residual,reaction=reaction)
