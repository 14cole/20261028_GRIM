"""Local, reciprocal surface impedance in the original Cartesian frame.

The projected law acts on a tangential current. Use a right-handed tangent
frame on each panel. Its axes cancel in the Galerkin products. The wave
kernels and all current constraints are the same as for a scalar surface.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import bsr_matrix, csr_matrix, hstack, vstack

from .assembly import Operator, fluxes, quadrature
from .boundary import skin_magnetic, sheet_scale
from .materials import impedance, ETA0
from .spatial import sampler
from .symmetry import flux_sectors
from .topology import check, norm, normals

_ROTATE = np.array([[0.,-1.],[1.,0.]])
_I = np.eye(2)
_SITES = np.vstack([np.eye(3),np.full(3,1./3)])


def spatial(blocks):
    return any(isinstance(b,dict) and any(callable(b.get(key)) or
               isinstance(b.get(key),dict) for key in ('impedance','sheet')) for b in blocks)


def tangent(t):
    u = t[:,1]-t[:,0]
    u /= norm(u)[:,None]
    return np.stack([u,np.cross(normals(t),u)],axis=1)


def project(world,frame):
    """Preserve an exactly isotropic input, including the sizing wave number."""
    scalar = world[...,0,0,None,None]
    if np.array_equal(world,scalar*np.eye(3)):
        # A rounded dot product between two frame axes can otherwise
        # send the isotropic law down a different remeshing path.
        return (scalar/ETA0)*_I
    left = frame[:,None]
    z = (left@world@left.swapaxes(-1,-2))/ETA0
    return (z+z.swapaxes(-1,-2))*.5


def terms(z,kind):
    """Return JJ, JM and MM loads for the given nonzero trace law."""
    if kind=='sheet':
        return z,None,None
    if kind=='film':
        return .5*z,None,.5*_ROTATE@np.linalg.inv(z)@_ROTATE
    # Dissipative auxiliary interior. W and Z commute. R and Z need not.
    delta = .25*np.sqrt(.5*(abs(z)**2).sum(axis=(-1,-2),keepdims=True))
    d = np.linalg.inv(2*z+delta*_I)
    w = .5*(_I+delta*d)
    return w@z,(.5*_I-w)@_ROTATE,_ROTATE@d@_ROTATE


def dual_terms(z):
    """Enforce the same discrete load after rotating (E, eta0 H)."""
    a,b,d = terms(z,'skin')
    other = -_ROTATE@np.linalg.inv(z)@_ROTATE
    e,f,g = terms(other,'skin')
    return .5*(a-g),.5*(b+f.swapaxes(-2,-1)),.5*(d-e)


def mass(t,frame,rule,weight):
    """Matrix of integrated half functions (x-p_i)/(2 area) on each panel."""
    area = .5*norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    xy = (t-t[:,:1])@frame.transpose(0,2,1)
    offset = (rule[:,:3]@xy)[:,:,None,:]-xy[:,None,:,:]
    test = offset*(rule[None,:,3]/(4*area[:,None]))[:,:,None,None]
    return np.einsum('bqia,bqja->bij',test@weight,offset)


def product(t,frame,rule,weight,j,m):
    gram = mass(t,frame,rule,weight)
    n = len(gram)
    block = bsr_matrix((gram,np.arange(n),np.arange(n+1)),shape=(3*n,3*n))
    return j.T@(block@m)


def pieces(mesh,block,cancel):
    ids = np.flatnonzero(mesh.block==block)
    for start in range(0,len(ids),1024):
        check(cancel)
        q = ids[start:start+1024]
        t = mesh.points[mesh.faces[q]]
        yield q,t,tangent(t)


class SurfaceLaws:
    def __init__(self,scene,ghz,cancel,*,dual_wall=False):
        self.dual_wall = dual_wall
        self.cancel = cancel
        self.functions = []
        self.free = np.array(['sheet' in b for b in scene.boundaries])
        self.region = scene.kind=='region'
        self.film = [self.region and 'sheet' in s and s.get('minus')!=s.get('plus')
                     for s in scene.boundaries]
        self.host = sheet_scale(scene)
        self.active = np.zeros(len(scene.boundaries),bool)
        self.ratio = 1.
        self.matched = self.hard = False
        self.span = 0.
        self.largest = 0.
        self.smallest = np.inf
        self.samples = 0
        for block,spec in enumerate(scene.boundaries):
            key = 'sheet' if self.free[block] else 'impedance'
            source = spec.get(key,0.)
            if not (callable(source) or isinstance(source,dict)):
                source = impedance(source,ghz,scene.root)
            self.functions.append(sampler(source,ghz,scene.root,key))
            state = None
            for _,t,frame in pieces(scene.mesh,block,cancel):
                z = self._evaluate(block,_SITES@t,frame,state)
                state = bool(np.any(z))
            self.active[block] = bool(state)
        self.planned_ratio = self.ratio

    def _evaluate(self,block,points,frame,previous):
        p = points.reshape(-1,3)
        world = self.functions[block](p).reshape(points.shape[:2]+(3,3))
        z = project(world,frame)
        self.samples += len(p)
        nz = (z!=0).any(axis=(-1,-2))
        if (nz.any() and not nz.all()) or (previous is not None and nz.any()!=previous):
            raise ValueError("Spatial impedance changes between PEC and finite values. Split the block at the rim")
        if not nz.any():
            return z
        resistance = np.linalg.eigvalsh(z.real)[...,0]
        if resistance.min() < -1.e-12:
            raise ValueError("Active surface tensor. The tangential resistance must be positive semidefinite")
        sv = np.linalg.svd(z,compute_uv=False)
        if sv.min()<1.e-6 or sv.max()>1.e4:
            raise ValueError("Singular or extreme tangential impedance. Use a separate PEC block or a physical layer")
        self.largest = max(self.largest,float(sv.max()))
        self.smallest = min(self.smallest,float(sv.min()))
        scale = 2. if self.free[block] else 1.
        x = np.linalg.eigvalsh(z.imag)
        medium = z*self.host[block]
        if not self.free[block] and np.any(np.linalg.svd(medium-_I,compute_uv=False)[...,1]<.03):
            self.matched = True
        v = medium[...,0,0]
        if np.allclose(medium,v[...,None,None]*_I,atol=1.e-15,rtol=1.e-13):
            # Preserve the scalar sizing rule, including the attenuation
            # test, when a spatial law is locally independent of direction.
            for kap in (-1j*v*scale,-1j/v/scale):
                beta = np.sqrt(1.+kap*kap)
                bound = (kap.real>0)&(abs(beta.imag)<.35*abs(beta.real))
                if bound.any():
                    self.ratio = max(self.ratio,float(abs(beta.real[bound]).max()))
        else:
            inductive = np.linalg.eigvalsh(medium.imag)[...,1]
            capacitive = np.linalg.eigvalsh(np.linalg.inv(medium).imag)[...,1]
            bound = max(0.,scale*float(inductive.max()),float(capacitive.max())/scale)
            self.ratio = max(self.ratio,float(np.hypot(1.,bound)))
        if self.ratio>6.:
            raise ValueError(f"Tensor surface wave resolution bound {self.ratio:.2f} exceeds the supported range")
        if np.any((resistance*ETA0<100)&(x[...,1]*ETA0>200)) or np.any(
                (resistance*ETA0<20)&(x[...,0]*ETA0<-100)):
            self.hard = True
        return z

    def loading(self,mesh,electric,magnetic,high):
        rule = quadrature('twelve' if high else 'six')
        total = csr_matrix((electric.shape[1],)*2,dtype=complex)
        for block,free in enumerate(self.free):
            kind = 'film' if self.film[block] else 'sheet' if free else 'skin'
            for q,t,frame in pieces(mesh,block,self.cancel):
                z = self._evaluate(block,rule[:,:3]@t,frame,self.active[block])
                if not self.active[block]:
                    continue
                change = np.linalg.norm(z-z.mean(axis=1,keepdims=True),axis=(-1,-2))
                peak = np.linalg.norm(z,axis=(-1,-2)).max(axis=1)
                self.span = max(self.span,float((change.max(1)/peak).max()))
                jj,jm,mm = dual_terms(z) if self.dual_wall and kind=='skin' else terms(z,kind)
                rows = (3*q[:,None]+np.arange(3)).ravel()
                a = electric[rows]
                value = product(t,frame,rule,jj,a,a)
                if mm is not None:
                    b = magnetic[rows]
                    value += product(t,frame,rule,mm,b,b)
                    if jm is not None:
                        cross = product(t,frame,rule,jm,a,b)
                        value += cross+cross.T
                total += value
        if self.ratio>self.planned_ratio*1.1:
            raise ValueError("Stronger surface wave on the new mesh. Split the material into better resolved blocks")
        return (.5*(total+total.T)).tocsr()

    def exterior(self,mesh,sym,k,high):
        from .regions import RegionalOperator
        j = fluxes(mesh)[0]
        free,finite = self.free[mesh.block],self.active[mesh.block]
        if np.any(finite&~free):
            m = skin_magnetic(mesh,finite,free)
            ej = hstack([j,csr_matrix(m.shape)],format='csr')
            mm = hstack([csr_matrix(j.shape),m],format='csr')
            both = vstack([ej,mm],format='csr')
            op = Operator(mesh,both,k,high=high,both=True)
            maps = [(ej,False),(mm,True)]
        else:
            ej,mm = j,None
            op = Operator(mesh,j,k,high=high)
            maps = [(ej,False)]
        load = self.loading(mesh,ej,mm,high)
        parts = flux_sectors(mesh,sym,maps,load)
        return RegionalOperator([op],load),ej,mm,parts

    def describe(self):
        return dict(points=self.samples,minimum_nonzero_ohm=(
                    self.smallest*ETA0 if np.isfinite(self.smallest) else None),
                    maximum_ohm=self.largest*ETA0,maximum_relative_deviation=self.span,
                    wave_bound=self.ratio,initial_bound=self.planned_ratio,
                    dual_wall=bool(self.dual_wall and np.any(self.active&~self.free)))
