"""Test a sparse prism interior as a load in the reciprocal surface solver."""
from contextlib import contextmanager
from time import perf_counter
from unittest.mock import patch

import numpy as np
from scipy.sparse import bmat,coo_matrix,csr_matrix,hstack,block_diag
from scipy.spatial import cKDTree

from fullwave import axial,direct,regions,symmetry
from fullwave.assembly import Operator,fluxes
from fullwave.regions import RegionalOperator
from fullwave.topology import check,index,norm
from . import prisms


def traces(mesh,pairs,media,subdivisions):
    """Read the matched triangle order of a complete uniform stack."""
    if pairs[0][0]!='pec' or pairs[-1][1]!='air' or len(pairs)<2:
        raise ValueError('Prisms require a complete layer from PEC to air')
    if any(a[1]!=b[0] for a,b in zip(pairs,pairs[1:])):
        raise ValueError('Prisms require ordered homogeneous layers')
    tags = [b for a,b in pairs[:-1]]
    rows = [np.flatnonzero(mesh.block==i) for i in range(len(pairs))]
    if not all(len(q)==len(rows[0]) for q in rows):
        raise ValueError('Prisms need identical tangential connectivity through the shell')
    skins = [index(mesh.triangles[q]) for q in rows]
    outside = skins[-1]
    f = outside.faces
    coords = []
    for m in skins:
        if len(m.points)!=len(outside.points):
            raise ValueError('Layer vertex counts differ')
        ids = np.empty(len(outside.points),int)
        ids[f] = m.faces
        if not np.array_equal(ids[f],m.faces) or len(np.unique(ids))!=len(ids):
            raise ValueError('Prism layers have inconsistent vertex maps')
        coords.append(m.points[ids])
    paths = [np.linspace(a,b,subdivisions,endpoint=False) for a,b in zip(coords,coords[1:])]
    dom = prisms.shell(np.concatenate(paths+[outside.points[None]]),f)
    if not np.array_equal(dom.boundary.faces,f):
        raise ValueError('Outermost skin must point into air')
    return dom,[media[name] for name in tags for _ in range(subdivisions)],rows[-1]


def jumps(dom):
    """The skew half-jump matrix on the outer surface in sparse storage."""
    t = dom.boundary.triangles
    r = t.mean(1,keepdims=True)-t
    z = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    a = (r@np.cross(z[:,None],r).transpose(0,2,1))/(4.*norm(z)[:,None,None]**2)
    count = len(t)*3
    ii = np.arange(count).reshape(-1,3)
    c = coo_matrix((a.ravel(),(np.repeat(ii,3,axis=1).ravel(),np.tile(ii,(1,3)).ravel())))
    h = dom.flux.T@c@dom.flux
    return (h-h.T)*.5


def sectors(dom,sym,load):
    """J is polar. Tangential electric DOFs are axial fluxes, transverse ones scalars."""
    m = dom.m
    n = dom.unknowns+m
    if sym.order==1:
        from scipy.sparse import eye
        return [symmetry.Sector(np.arange(n),(eye(n,format='csr'),),np.ones(n))]
    skin = dom.boundary
    _,edges = fluxes(skin)
    direction = dom.flux.T@np.repeat(skin.triangles.mean(1),3,axis=0)
    tree = cKDTree(skin.points)
    def action(r):
        idx,sign = symmetry._edge_action(skin,sym,r,edges,direction,tree)
        point = tree.query((skin.points-sym.center)@r.T+sym.center)[1]
        for p in dom.x[:-1]:
            if norm((p-sym.center)@r.T+sym.center-p[point]).max()>skin.size*1.e-9:
                raise ValueError('Inner skin changes under the rotation or reflection')
        ids = [idx]+[idx+(i+1)*m for i in range(dom.layers)]
        ids.extend(point+(dom.layers+1)*m+i*len(point) for i in range(dom.layers))
        vector = np.concatenate(ids)
        signs = np.r_[sign,np.tile(sign*round(np.linalg.det(r)),dom.layers),
                      np.ones(dom.layers*len(point))]
        symmetry.verify_load(load,vector,signs)
        return vector,signs
    return symmetry._decompose(sym,action,n)


def supports(dom,edges):
    """Use edge centers, then transverse midpoints, for the spatial sorting only."""
    outer = dom.x[-1][edges].mean(1)
    return np.vstack([outer]+[p[edges].mean(1) for p in dom.x[:0:-1]]+
                     [.5*(a+b) for a,b in zip(dom.x,dom.x[1:])])


def system(dom,sym,k,media,high,region_rows=None,faces=None,*,order=3,base=None):
    """Keep the sparse block intact. Interior degrees have no radiating map."""
    tic = perf_counter()
    m = dom.m
    n = dom.unknowns+m
    h,stats = prisms.assemble(dom,k,media,order,base=base)
    cross = hstack([jumps(dom),csr_matrix((m,n-2*m))],format='csr')
    load = bmat([[None,cross],[cross.T,1j/k*h]],format='csr')
    load.sum_duplicates()
    load.eliminate_zeros()
    local = perf_counter()
    groups = sectors(dom,sym,load)
    orbit = perf_counter()
    trace = hstack([block_diag([dom.flux,dom.flux]),csr_matrix((2*dom.flux.shape[0],n-2*m))],format='csr')
    outside = Operator(dom.boundary,trace,k,high=high,both=True)
    op = RegionalOperator([outside],load)
    op.locations = supports(dom,fluxes(dom.boundary)[1])
    j,u = trace[:dom.flux.shape[0]],trace[dom.flux.shape[0]:]
    if region_rows is not None:
        # Fields and interior probes use the complete interface list.
        # All supports buried strictly below the outer boundary are dark.
        ids = (3*region_rows[:,None]+np.arange(3)).ravel()
        scatter = coo_matrix((np.ones(len(ids)),(ids,np.arange(len(ids)))),shape=(3*faces,len(ids)))
        j,u = (scatter@j).tocsr(),(scatter@u).tocsr()
    stats.update(local_s=local-tic,symmetry_s=orbit-local,setup_s=perf_counter()-tic,
                 dof=n,load_nnz=int(load.nnz),surface_edges=m,
                 sector_sizes=[len(g.rows) for g in groups])
    return (op,j,u,groups),stats


@contextmanager
def active(subdivisions,records,high=None):
    """Local adapter for experiments only. No production monkey patches."""
    original = direct.support_points
    def locations(op):
        return op.locations if hasattr(op,'locations') else original(op)
    def build(mesh,sym,k,pairs,media,fine,cancel,screen,laws):
        check(cancel)
        if laws is not None or screen is not None and any(s is not None for s in screen):
            raise ValueError('The prism trial does not include sheets or surface impedances')
        dom,properties,rows = traces(mesh,pairs,media,subdivisions)
        check(cancel)
        blocks,stats = system(dom,sym,k,properties,fine if high is None else high,rows,len(mesh.faces))
        records.append(stats)
        return blocks
    with (patch.object(direct,'support_points',locations),patch.object(axial,'support_points',locations),
          patch.object(regions,'transmission_system',build)):
        yield
