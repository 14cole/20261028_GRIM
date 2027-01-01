"""Two-medium Müller equation on a smooth revolution of a piecewise smooth curve.

Independent high-order Nyström integration. The meridian parameter is
arc length and the azimuthal harmonics are exp(i m phi). Use ordinary
electric and magnetic tangential traces, with h = eta0 H.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.linalg import solve
from scipy.special import roots_legendre

from .ring_sources import excitation


def gaussian(n):
    x,w = roots_legendre(n)
    return .5*(1.+x),.5*w


class Profile:
    def __init__(self,profile,parts,grading):
        self.sphere = np.isscalar(profile)
        t = np.arange(parts+1)/parts
        y = np.minimum(t,1.-t)
        y = np.where(t<=.5,.5*(2.*y)**grading,1.-.5*(2.*y)**grading)
        if self.sphere:
            self.radius = float(profile)
            self.x = np.pi*y[:-1]
            self.h = np.pi*np.diff(y)*self.radius
        else:
            v = np.asarray(profile)
            if np.any(v[:,0]<=0) or not np.array_equal(v[-1],v[0]):
                raise ValueError("Use the prescribed closed off-axis loop")
            points = v[:-1,None]+np.diff(v,axis=0)[:,None]*y[:-1,None]
            self.x = points.reshape(-1,2)
            delta = np.roll(self.x,-1,axis=0)-self.x
            self.h = np.linalg.norm(delta,axis=1)
            self.t = delta/self.h[:,None]

    def at(self,index,s):
        if self.sphere:
            a = self.x[index]+s*self.h[index]/self.radius
            t = np.column_stack((np.cos(a),-np.sin(a)))
            return self.radius*np.column_stack((-t[:,1],t[:,0])),t
        t = self.t[index]
        return self.x[index]+t*(s*self.h[index])[:,None],t


def changes(k,kb,d):
    """Cancel the entire 1/R^3 symbol before multiplying direction cosines."""
    a = -1j*k*d
    b = -1j*kb*d
    x,y = np.exp(a),np.exp(b)
    e,f = x*(a-1.),y*(b-1.)
    z = x*a*a-y*b*b
    u,v = (e-f)-z,z-3.*(e-f)
    tiny = np.maximum(abs(a),abs(b))<.07
    if np.any(tiny):
        p,q = a[tiny],b[tiny]
        aa,bb = 0.,0.
        pn,qn = p,q
        for n in range(2,11):
            pn,qn = pn*p,qn*q
            term = ((n-1)/math.factorial(n))*(pn-qn)
            aa -= (n-1)*term
            bb += (n-3)*term
        u[tiny],v[tiny] = aa,bb
    return (1j/k)*u,(1j/k)*v,e,f


def angular(test,source,k,eps,mu,last,quad):
    """Return tangential T, K0-eps Ki and K0-mu Ki after azimuthal averaging."""
    p,t = test
    q,u = source
    g,w = gaussian(quad)
    kb = k*np.sqrt(eps*mu)
    # Six even entries and six odd entries, in row-major order per dyad.
    result = np.empty((last+1,3,2,2,len(p)),complex)
    for start in range(0,len(p),512):
        part = slice(start,min(start+512,len(p)))
        r,z = p[part].T[:,:,None]
        a,b = q[part].T[:,:,None]
        tr,tz = t[part].T[:,:,None]
        sr,sz = u[part].T[:,:,None]
        dr,dz = r-a,z-b
        h = np.hypot(dr,dz)/np.sqrt(r*a)
        if not (h>0.).all():
            raise ValueError("A self sample was not split around the collocation node")
        # Split away the regular part of the circle to avoid losing the
        # high azimuthal modes to the last few points of the sinh rule.
        bound = .45
        scale = np.arcsinh(bound/h)
        far = np.broadcast_to(bound+(np.pi-bound)*g,(len(h),quad))
        phi = np.column_stack((h*np.sinh(scale*g),far))
        weight = .5*np.column_stack((w*h*scale*np.cosh(scale*g),
                                    np.broadcast_to(w*(np.pi-bound),far.shape)))
        omc = 2.*np.sin(.5*phi)**2
        c,sn = 1.-omc,np.sin(phi)
        d2 = dr*dr+dz*dz+2.*r*a*omc
        d = np.sqrt(d2)
        v,w0,e,f = changes(k,kb,d)
        # 2 for the even extension and 1/(4 pi) for the Green function
        # were absorbed into the half weight above and 1/pi here.
        factor = weight/(np.pi*d*d2)
        v,w0 = v*factor,w0*(factor/d2)
        ax = tr*(dr+a*omc)+tz*dz
        ay = sr*(dr-r*omc)+sz*dz
        tt = v*(tr*sr*c+tz*sz)+w0*ax*ay
        tp = -sn*(v*tr+w0*ax*r)
        pt = sn*(v*sr-w0*ay*a)
        pp = v*c+w0*(a*r)*sn**2
        del ax,ay,v,w0
        # K = curl of the vector single layer. Keep the distance
        # multiplying the strongest singularity in cancellation-free form
        # for two points on the same straight line.
        dx,dy = tz*dr-tr*dz,sz*dr-sr*dz
        straight = (tr==sr)&(tz==sz)
        dx,dy = np.where(straight,0.,dx),np.where(straight,0.,dy)
        cross = ((tz*sr-tr*sz)*a+sr*dx)*sn
        bridge = dx+(tr*dz-tz*r)*omc
        returning = -dy+(-sr*dz-sz*a)*omc
        around = -dz*sn
        le = factor*(e-eps*f)
        lm = factor*(e-mu*f)
        even = np.stack([tt,pp,le*bridge,le*returning,lm*bridge,lm*returning])
        odd = np.stack([tp,pt,le*cross,le*around,lm*cross,lm*around])
        co,si = np.ones_like(c),np.zeros_like(c)
        for m in range(last+1):
            yy = np.einsum('kij,ij->ki',even,co)
            zz = 1j*np.einsum('kij,ij->ki',odd,si)
            target = result[m,:,:,:,part]
            target[0,0,0],target[0,1,1] = yy[:2]
            target[0,0,1],target[0,1,0] = zz[:2]
            target[1:,0,0],target[1:,1,1] = zz[2::2],zz[3::2]
            target[1:,0,1],target[1:,1,0] = yy[2::2],yy[3::2]
            if m<last:
                co,si = co*c-si*sn,si*c+co*sn
    return result


def basis(nodes,points):
    weights = np.ones((*points.shape,len(nodes)))
    for i,x in enumerate(nodes):
        for j,y in enumerate(nodes):
            if i!=j:
                weights[...,i] *= (points-y)/(x-y)
    return weights


def assemble(profile,p,k,eps,mu,last,quad,order):
    nodes,w = gaussian(p)
    blocks = len(profile.h)
    n = blocks*p
    panel = np.repeat(np.arange(blocks),p)
    xi = np.tile(nodes,blocks)
    points,tangent = profile.at(panel,xi)
    area = points[:,0]*profile.h[panel]*np.tile(w,blocks)
    matrices = np.zeros((last+1,3,2,2,n,n),complex)
    kernel = lambda x,y: angular(x,y,k,eps,mu,last,quad)
    delta = np.arange(blocks)[None,:]-panel[:,None]
    near = abs(delta)<=1
    if not profile.sphere:
        near |= abs(delta)==blocks-1
    i,j = np.nonzero(~near[:,panel])
    if len(i):
        matrices[...,i,j] = kernel((points[i],tangent[i]),(points[j],tangent[j]))*area[j]
    # On each near panel interpolate the unknown on its own nodes,
    # then integrate with a separate, noncoincident rule.
    def close(rows,cells,location,scale):
        ix = np.repeat(cells,location.shape[1])
        test = np.repeat(rows,location.shape[1])
        y = profile.at(ix,location.ravel())
        result = kernel((points[test],tangent[test]),y)
        result = result.reshape(*result.shape[:-1],*location.shape)
        b = basis(nodes,location)
        measure = y[0][:,0].reshape(location.shape)*profile.h[cells,None]*scale
        local = np.einsum('...kq,kqp->...kp',result,b*measure[...,None])
        columns = cells[:,None]*p+np.arange(p)[None,:]
        matrices[...,rows[:,None],columns] += local
    x,wt = gaussian(order)
    for sign in (-1,1):
        rows = np.arange(n)
        length = xi if sign<0 else 1.-xi
        close(rows,panel,xi[:,None]+sign*length[:,None]*x**3,
              (3.*wt*x*x)*length[:,None])
        adjacent = (panel+sign)%blocks
        if profile.sphere:
            rows = rows[(panel+sign>=0)&(panel+sign<blocks)]
        s = x*x if sign>0 else 1.-x*x
        close(rows,adjacent[rows],np.broadcast_to(s,(len(rows),len(s))),2.*wt*x)
    return matrices,(points,tangent),area


def fields(angles,profile,k,eps,mu,last=9,p=4,quad=36,order=12):
    a,surface,w = assemble(profile,p,k,eps,mu,last,quad,order)
    angles = np.deg2rad(angles)
    n = len(w)
    rotation = np.kron([[0.,-1.],[1.,0.]],np.eye(n))
    output = np.zeros((len(angles),2),complex)
    residuals,terms = [],[]
    for m in range(last+1):
        # Integrate the source tangents, in (meridional, azimuthal) order.
        t,e,h = a[m].transpose(0,1,3,2,4).reshape(3,2*n,2*n)
        matrix = np.block([[t,e+.5*(1.+eps)*rotation],
                           [-h-.5*(1.+mu)*rotation,t]])
        b = -excitation(angles,surface,k,m)
        rhs = b.reshape(4*n,-1)
        solution = solve(matrix,rhs,assume_a='gen',check_finite=False)
        residuals.append(float(np.linalg.norm(matrix@solution-rhs)/np.linalg.norm(rhs)))
        # Project the exterior equivalent currents on each receive vector.
        # The test harmonic has the opposite index, so reverse the two
        # odd incident coefficients. For M use -(e x r) as the test.
        j,l = np.split(solution.reshape(4,n,len(angles),2),2)
        vt,vf = b[0,:,:,0],-b[1,:,:,0]
        ht,hf = -b[0,:,:,1],b[1,:,:,1]
        vv = vt*j[0,:,:,0]+vf*j[1,:,:,0]+ht*l[0,:,:,0]+hf*l[1,:,:,0]
        hh = ht*j[0,:,:,1]+hf*j[1,:,:,1]-vt*l[0,:,:,1]-vf*l[1,:,:,1]
        term = (-1j*k*(1. if m else .5))*np.stack([w@vv,w@hh],axis=1)
        terms.append(float(abs(term).max()))
        output += term
    return output,dict(last=last,nodes=p,angular=quad,near=order,tests=n,
                       columns=4*n,residuals=residuals,terms_m=terms)
