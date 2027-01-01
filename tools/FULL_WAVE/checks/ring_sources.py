"""Independent Maxwell transmission reference from auxiliary rings of dipoles.

Use a cylindrical Fourier expansion of the incident and radiated fields.
Fit tangential continuity in a weighted least squares system. All sources
are outside their region of evaluation. No surface integral operators,
edge functions, mesh generation or currents from the production solver.
"""
from __future__ import annotations

import numpy as np
from scipy.linalg import lstsq
from scipy.special import jv,roots_legendre


def transmit(tangents,source,k,medium,last,quad):
    """Trace of unit azimuthal electric and magnetic ring dipoles by order.

    The observation point is (r,0,z), source (a cos u,a sin u,b).
    Average over u with exp(i m u). The current follows increasing u.
    Integrate its scalar potential by parts around the closed ring so
    only the first spatial derivatives of exp(-ikR)/R are required.
    """
    pt,t = tangents
    n,s = len(pt),len(source)
    x,w = roots_legendre(quad)
    x,w = .5*(1.+x),.5*w
    out = np.empty((last+1,4,n*s),complex)
    for base in range(0,n*s,2048):
        i = np.arange(base,min(base+2048,n*s))
        r,z = pt[i//s].T[:,:,None]
        tr,tz = t[i//s].T[:,:,None]
        a,b = source[i%s].T[:,:,None]
        dr,dz = r-a,z-b
        h = np.hypot(dr,dz)/np.sqrt(r*a)
        if not (h>0.).all():
            raise ValueError("An auxiliary source is on the test surface")
        # The closest complex singularity has imaginary part 2 asinh(h/2).
        # Resolve that scale without a uniform grid on the entire circle.
        scale = np.arcsinh(np.pi/h)
        u = h*np.sinh(x*scale)
        weight = w*(h*scale/np.pi)*np.cosh(x*scale)
        omc = 2*np.sin(.5*u)**2
        c,sn = 1.-omc,np.sin(u)
        dist = np.sqrt(dr*dr+dz*dz+2*r*a*omc)
        g = weight*np.exp((-1j*k)*dist)/dist
        d = (1.-1j/(k*dist))*g/dist
        dg = d*(tr*(dr+a*omc)+tz*dz)
        curl = d*(-tr*dz*c+tz*(dr-r*omc))
        co,si = np.ones_like(c),np.zeros_like(c)
        for m in range(last+1):
            def integrate(q,f):
                return np.einsum('ij,ij->i',q,f)
            cs = si*sn
            nt = (-1j*tr[:,0]*integrate(g,cs) + (m/(a[:,0]*k))*integrate(co,dg))
            np_ = integrate(g,co*c)-(m*m/(k*k*a[:,0]*r[:,0]))*integrate(g,co)
            mt = integrate(curl,co)
            mp = (-1j*dz[:,0])*integrate(d,cs)
            out[m,:,base:base+len(i)] = np.stack([nt,np_,mt,mp])
            if m<last:
                co,si = co*c-si*sn,si*c+co*sn
    out = out.reshape(last+1,4,n,s)
    v,u = out[:,:2],out[:,2:]
    return np.concatenate([np.concatenate([v,u],axis=-1),
                           np.concatenate([u/medium,-v/medium],axis=-1)],axis=1)


def harmonics(theta,points,k,m):
    """mth coefficient of a plane wave, alone and times cos and sin."""
    r,z = points.T[:,:,None]
    a = r*k*np.sin(theta)
    phase = np.exp((1j*k)*z*np.cos(theta))
    def order(n):
        return (1j**n)*jv(n,a)*phase
    low,high = order(m-1),order(m+1)
    return order(m),.5*(low+high),-.5j*(low-high)


def excitation(angles,surface,k,m):
    points,t = surface
    tr,tz = t.T[:,:,None]
    j,c,s = harmonics(angles,points,k,m)
    vt = tr*c*np.cos(angles)-tz*j*np.sin(angles)
    vp = -s*np.cos(angles)
    ht,hp = tr*s,c
    # Magnetic field in free space is E x r for inward illumination.
    return np.stack([np.stack([-vt,-ht],axis=-1),
                     np.stack([-vp,-hp],axis=-1),
                     np.stack([ht,-vt],axis=-1),
                     np.stack([hp,-vp],axis=-1)])


def radiate(angles,sources,k,m,solution):
    # Outward phase uses the opposite sine coefficient.
    _,c,s = harmonics(angles,sources,k,m)
    y = np.cos(angles)*s
    ne,nm = np.split(solution,2)
    return np.stack([(y*ne[:,:,0]-c*nm[:,:,0]).sum(0),
                     (c*ne[:,:,1]+y*nm[:,:,1]).sum(0)],axis=1)


def ball(radius,n):
    """Exact smooth meridian, distinct source spheres on either side."""
    a,w = roots_legendre(3*n)
    phase = (a+1)*.5*np.pi
    q = (np.arange(n)+.5)*np.pi/n
    x = np.column_stack([np.sin(phase),np.cos(phase)])
    sources = np.column_stack([np.sin(q),np.cos(q)])
    t = np.column_stack([x[:,1],-x[:,0]])
    return (x*radius,t),np.sqrt(w*x[:,0]),radius*.66*sources,radius*1.5*sources


def polygon(profile,depth,even,step=.7):
    """Geometrically cluster sources on the two bisectors of each corner."""
    p = np.array(profile[:-1])
    delta = np.diff(profile,axis=0)
    length = np.linalg.norm(delta,axis=1)
    t = delta/length[:,None]
    normal = np.column_stack([-t[:,1],t[:,0]])
    bisector = normal+np.roll(normal,1,axis=0)
    bisector /= np.linalg.norm(bisector,axis=1)[:,None]
    # The meridian here is convex and traversed clockwise.
    if not np.array_equal(p[0],profile[-1]):
        raise ValueError("Expected a closed loop off the axis")
    def sources(sign):
        base = np.minimum(length,np.roll(length,1))
        distances = (.46*base[:,None])*np.exp(-step*np.arange(depth))
        near = p[:,None]+sign*bisector[:,None]*distances[:,:,None]
        at = np.arange(1,even+1)/(even+1)
        flat = p[:,None]+delta[:,None]*at[None,:,None]+sign*normal[:,None]*(.25*length[:,None,None])
        s = np.vstack([near.reshape(-1,2),flat.reshape(-1,2)])
        tangent = (s[:,None]-p[None])*normal[None]
        inside = (tangent.sum(axis=2)<0.).all(axis=1)
        if not np.all(inside==(sign<0)) or s[:,0].min()<=0:
            raise ValueError("Wrong side or nonpositive radius for an auxiliary ring")
        return s

    # Gauss integration on geometrically graded subintervals.
    cuts = .5*np.exp(-step*np.arange(depth,-1,-1))
    cuts = np.r_[0.,cuts,1.-cuts[-2::-1],1.]
    x,w = roots_legendre(3)
    spans = np.diff(cuts)
    at = (cuts[:-1,None]+.5*(1.+x[None,:])*spans[:,None]).ravel()
    wt = (.5*spans[:,None]*w[None,:]).ravel()
    points = (p[:,None]+delta[:,None]*at[None,:,None]).reshape(-1,2)
    t = np.repeat(t,len(at),axis=0)
    measure = np.sqrt(points[:,0]*(length[:,None]*wt[None,:]).ravel())
    return (points,t),measure,sources(-1.),sources(1.)


def fields(angles,geometry,k,eps,mu,last=9,quad=80,cut=1.e-11):
    surface,w,exterior,interior = geometry
    x = np.deg2rad(angles)
    z = np.sqrt(mu/eps)
    a = transmit(surface,exterior,k,1.,last,quad)
    b = transmit(surface,interior,k*np.sqrt(eps*mu),z,last,quad)
    y = np.zeros((len(x),2),complex)
    residuals,terms,ranks = [],[],[]
    for m in range(last+1):
        matrix = np.concatenate([a[m],-b[m]],axis=2)
        matrix *= w[None,:,None]
        matrix = matrix.reshape(-1,matrix.shape[-1])
        norm = np.linalg.norm(matrix,axis=0)
        matrix /= norm
        rhs = excitation(x,surface,k,m)*w[None,:,None,None]
        rhs = rhs.reshape(len(matrix),-1)
        u,_,rank,_ = lstsq(matrix,rhs,cond=cut,lapack_driver='gelsy',check_finite=False)
        ranks.append(int(rank))
        residuals.append(float(np.linalg.norm(matrix@u-rhs)/np.linalg.norm(rhs)))
        p = (u/norm[:,None])[:2*len(exterior)]
        p = p.reshape(len(p),len(x),2)
        term = (1. if not m else 2.)*radiate(x,exterior,k,m,p)
        terms.append(float(abs(term).max()))
        y += term
    return y,dict(ranks=ranks,residuals=residuals,terms_m=terms,tests=len(w),
                  sources=len(exterior),columns=len(norm),m=last,quadrature=quad,rcond=cut)
