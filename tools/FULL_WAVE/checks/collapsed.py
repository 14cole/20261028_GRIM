"""H(curl) extension to a bevel face born on a conducting ridge.

The tangential edge lift on an initially collapsed wedge must have
zero derivative at the metal. Give its neighbors exactly the same
lift on the common faces. Keep the gradients of nodal potentials.
"""
from contextlib import contextmanager
from unittest.mock import patch

import numpy as np
from scipy.spatial import cKDTree

from fullwave import axial,bevel,direct,regions
from fullwave.assembly import quadrature
from fullwave.topology import check,index,norm
from . import prisms,prism_sparse
from .prisms import G,T,J,K


DIFF = np.eye(3)[K]-np.eye(3)[J]


def basis(l,w,mark,power):
    """First tangential level and the three transverse edges, local orientations."""
    edge,curl = prisms.reference(l,1.)
    h = edge[3:6]
    spin = np.cross(T,h)
    hcurl = curl[3:6]-spin
    s = np.asarray(mark,float)[...,None]*(1.-w)**(power-1)
    factor = w*(1.-s*(1.-w))
    derivative = 1.-s*(1.-(1.+power)*w)
    tangential = factor*h
    rotation = derivative*spin+factor*hcurl
    transverse = w*G+l[:,None]*T-DIFF.T@tangential
    mass = np.concatenate([tangential,transverse],axis=-2)
    curl = np.concatenate([rotation,-DIFF.T@rotation],axis=-2)
    return mass,curl


def collapsed(bottom):
    sides = bottom[:,[1,2,0]]-bottom
    radius = norm(sides).max(axis=1)
    straight = norm(np.cross(sides[:,0],sides[:,1]))<1.e-11*radius**2
    if (radius==0.).any():
        raise ValueError('An isolated point is not a conducting ridge')
    return straight


def jacobian(bottom,delta):
    """Check sign on (0,1] after factoring out the simple root at the PEC."""
    u,v = bottom[:,1]-bottom[:,0],bottom[:,2]-bottom[:,0]
    a,b = delta[:,1]-delta[:,0],delta[:,2]-delta[:,0]
    linear = np.cross(u,b)+np.cross(a,v)
    quadratic = np.cross(a,b)
    lo = np.minimum((delta@linear[...,None])[:,:,0],(delta@(linear+quadratic)[...,None])[:,:,0])
    scale = np.maximum(norm(u),norm(v))**2*norm(delta).max(1)
    if (lo<=scale[:,None]*1.e-11).any():
        raise ValueError('A beveled wedge folds or has a multiple zero at the metal')
    return float(lo.min())


def element(bottom,top,k,eps,mu,order,mark,power):
    delta = top-bottom
    closed = collapsed(bottom)
    minimum = np.inf
    if closed.any():
        if not mark[closed].all():
            raise ValueError('A collapsed cell needs regular traces on all three sides')
        minimum = jacobian(bottom[closed],delta[closed])
    if not closed.all():
        minimum = min(minimum,prisms.check_jacobian(bottom[~closed],delta[~closed]))
    volume = 0.
    grid,weights = np.polynomial.legendre.leggauss(max(power+2,order))
    mat = np.zeros((len(top),9,9),complex)
    code = mark.astype(int)@np.array([1,2,4])
    patterns = (np.arange(8)[:,None] & np.array([1,2,4]))!=0
    for w,weight in zip((grid+1.)*.5,weights*.5):
        t = bottom+w*delta
        jac = np.empty_like(t)
        jac[:,:2] = t[:,1:]-t[:,:1]
        for site in quadrature('six'):
            l = site[:3]
            jac[:,2] = l@delta
            det = np.linalg.det(jac)
            if (det<=0.).any():
                raise ValueError('Inverted wedge')
            mass,curl = basis(l,w,patterns,power)
            e = mass[code]@np.linalg.inv(jac).transpose(0,2,1)
            h = (curl[code]@jac)/det[:,None,None]
            factor = .5*site[3]*weight*det
            volume += factor.sum()
            mat[:,3:,3:] += factor[:,None,None]*(
                (h@h.transpose(0,2,1))/mu-k*k*eps*(e@e.transpose(0,2,1)))
    return mat,volume,minimum


class Bottom:
    """Assign one profile to each shared edge of the first prism layer."""
    def __init__(self,dom,power):
        if not 1<=power<=12:
            raise ValueError('Use a lift order from 1 through 12')
        self.power = power
        self.ridge = collapsed(dom.x[0,dom.boundary.faces])
        edge = dom.flux.indices.reshape(-1,3)
        affected = np.zeros(dom.m,bool)
        affected[edge[self.ridge]] = True
        self.mark = affected[edge]

    def __call__(self,sl,bottom,top,k,eps,mu,order):
        mark = self.mark[sl]
        ids = mark.any(axis=1)
        if not ids.any():
            return prisms.element(bottom,top,k,eps,mu,order)
        mat,volume,minimum = element(bottom[ids],top[ids],k,eps,mu,order,mark[ids],self.power)
        if ids.all():
            return mat,volume,minimum
        full = np.empty((len(ids),9,9),complex)
        full[ids] = mat
        full[~ids],rest,lo = prisms.element(bottom[~ids],top[~ids],k,eps,mu,order)
        return full,volume+rest,min(minimum,lo)


def traces(mesh,shape,depths,pairs,media,subdivisions):
    if (len(pairs)!=len(depths) or not depths[-1]>0. or depths[0]!=0. or
            pairs[0][0]!='pec' or pairs[-1][1]!='air' or
            any(a[1]!=b[0] for a,b in zip(pairs,pairs[1:]))):
        raise ValueError('A complete mitered and beveled dielectric stack is required')
    ids = np.flatnonzero(mesh.block==len(pairs)-1)
    outside = index(mesh.triangles[ids])
    query = shape.support+depths[-1]*shape.motion
    dist,vertices = cKDTree(outside.points).query(query)
    f = outside.faces
    tol = outside.size*1.e-10
    if dist.max()>tol or not np.array_equal(f,vertices):
        raise ValueError('Outside surface does not correspond to the transport mesh')
    core = np.empty_like(outside.points)
    core[vertices] = shape.support
    if norm(core[f]-shape.support).max()>tol:
        raise ValueError('No unique path between the core and the exposed boundary')
    levels = np.concatenate([np.linspace(a,b,subdivisions,endpoint=False)
                             for a,b in zip(depths,depths[1:])])
    paths = core[None]+(levels/depths[-1])[:,None,None]*(outside.points-core)[None]
    dom = prisms.shell(np.concatenate([paths,outside.points[None]]),f)
    if not np.array_equal(f,dom.boundary.faces):
        raise ValueError('The outer boundary must be oriented toward the exterior')
    properties = [media[name] for a,name in pairs[:-1] for _ in range(subdivisions)]
    return dom,properties,ids


@contextmanager
def active(subdivisions,power,records):
    """Run the experimental elements through the complete solver for a sweep."""
    ordinary = bevel.Bevel
    current = {}
    remesh = bevel.BeveledStack.remesh
    original = direct.support_points
    def locations(op):
        return op.locations if hasattr(op,'locations') else original(op)
    def capture(*args):
        current['shape'] = ordinary(*args)
        return current['shape']
    def remember(self,m,blocks,depths,h,max_faces,cancel):
        current['depths'] = depths
        return remesh(self,m,blocks,depths,h,max_faces,cancel)
    def build(mesh,sym,k,pairs,media,fine,cancel,screen,laws):
        check(cancel)
        if laws is not None or screen is not None and any(s is not None for s in screen):
            raise ValueError('Exclude films and surface impedances')
        dom,props,ids = traces(mesh,current['shape'],current['depths'],pairs,media,subdivisions)
        base = Bottom(dom,power)
        blocks,stats = prism_sparse.system(dom,sym,k,props,fine,ids,len(mesh.faces),base=base)
        stats.update(collapsed=int(base.ridge.sum()),changed=int(base.mark.any(axis=1).sum()))
        records.append(stats)
        return blocks
    with (patch.object(bevel,'Bevel',capture),patch.object(bevel.BeveledStack,'remesh',remember),
          patch.object(direct,'support_points',locations),patch.object(axial,'support_points',locations),
          patch.object(regions,'transmission_system',build)):
        yield
