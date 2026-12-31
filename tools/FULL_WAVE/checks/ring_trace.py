"""Independent Galerkin check on exact surfaces of revolution.

A meridian graph may branch. Normal flux is linear along a straight
generator and continuous at every shared circle. The azimuthal surface
current is piecewise constant. Use Fourier harmonics in azimuth. All
integrals are in meridian arclength and angle, without triangles or
native routines. This reference is deliberately limited to electric
sheets in air and PEC or Leontovich skins, with modest electrical size.
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.linalg import solve
from scipy.sparse import coo_matrix
from scipy.special import jv

from .reference import C,ETA


@lru_cache(None)
def gauss(order):
    x,w = np.polynomial.legendre.leggauss(order)
    return (1.+x)/2,w/2


@dataclass
class Generators:
    start: np.ndarray
    end: np.ndarray
    length: np.ndarray
    tangent: np.ndarray
    free: np.ndarray
    z: np.ndarray

    def __len__(self):
        return len(self.start)


def divide(geometry,spacing,grading):
    parts,_,impedances = geometry
    start,end,free,z = [],[],[],[]
    for law,label,_,_,polyline in parts:
        if law not in (1,2):
            raise ValueError('Only sheets and opaque conductors in air')
        for p,q in zip(polyline,polyline[1:]):
            p,q = np.asarray(p,float),np.asarray(q,float)
            length = np.linalg.norm(p-q)
            if length<=0. or min(p[0],q[0])<0. or p[0]+q[0]==0.:
                raise ValueError('Invalid generator')
            count = max(2,int(np.ceil(length/spacing)))
            rim = np.exp2(-np.arange(1,grading+1))/count
            u = np.sort(np.r_[np.arange(count+1)/count,rim,1.-rim])
            x = p+(q-p)*u[:,None]
            x[0],x[-1] = p,q
            start.extend(x[:-1])
            end.extend(x[1:])
            free.extend([law==1]*(len(x)-1))
            z.extend([impedances.get(label,0.)/ETA]*(len(x)-1))
    a,b = np.array(start),np.array(end)
    h = np.linalg.norm(b-a,axis=1)
    return Generators(a,b,h,(b-a)/h[:,None],np.array(free),np.array(z,complex))


def mapping(g,magnetic,bridge=False):
    # Meridian flux is rho times the current along the tangent.
    # Each endpoint contributes one signed current at its circle.
    at = {}
    shorted = set()
    active = ~g.free & (g.z!=0) if magnetic else np.ones(len(g),bool)
    for i in range(len(g)):
        for j,point in enumerate([g.start[i],g.end[i]]):
            if point[0]==0.:
                continue
            key = tuple(point)
            if g.free[i] and not g.z[i]:
                shorted.add(key)
            if active[i]:
                at.setdefault(key,[]).append((3*i+j,2*j-1))
    rows,columns,weights = [],[],[]
    count = 0
    for node,ends in at.items():
        if magnetic and node in shorted and not bridge:
            continue
        a,s = ends[0]
        for b,t in ends[1:]:
            rows.extend([a,b])
            columns.extend([count]*2)
            weights.extend([s,-t])
            count += 1
    for i in np.flatnonzero(active):
        rows.append(3*i+2)
        columns.append(count)
        weights.append(1.)
        count += 1
    return coo_matrix((weights,(rows,columns)),shape=(3*len(g),count)).tocsr()


def ring_kernel(r,R,dz,k,modes,order):
    """Angular traces of G, H=(dG/drange)/range, and (cos(angle)-1) H.

    Scale the first interval by the distance between the rings, with
    a sinh transformation. Keep the small difference cos(angle)-1
    explicit all the way through the curl contraction.
    """
    distance2 = (r-R)**2+dz**2
    scale = np.sqrt(distance2/(r*R))
    if not np.all(scale>0.):
        raise ValueError('Coincident quadrature nodes on generating segments')
    cut = .35
    u,w = gauss(order)
    end = np.arcsinh(cut/scale)
    angle = end[:,None]*u
    theta = scale[:,None]*np.sinh(angle)
    weight = scale[:,None]*end[:,None]*np.cosh(angle)*w
    u,w = gauss(order+modes)
    outside = cut+(np.pi-cut)*u
    theta = np.concatenate((theta,np.broadcast_to(outside,(len(r),len(u)))),axis=1)
    weight = np.concatenate((weight,np.broadcast_to((np.pi-cut)*w,(len(r),len(u)))),axis=1)
    loss = 2*np.sin(theta/2)**2
    dist = np.sqrt(distance2[:,None]+2*(r*R)[:,None]*loss)
    kernel = weight*np.exp(-1j*k*dist)/(2*np.pi*dist)
    h = -(1.+1j*k*dist)*kernel/dist**2
    ch = -loss*h
    G = np.empty((modes+1,len(r)),complex)
    H = np.empty((modes,len(r)),complex)
    delta = np.empty_like(H)
    cosine = 1.-loss
    older,now = cosine,np.ones_like(cosine)
    for m in range(modes+1):
        G[m] = np.einsum('ij,ij->i',now,kernel)
        if m<modes:
            H[m] = np.einsum('ij,ij->i',now,h)
            delta[m] = np.einsum('ij,ij->i',now,ch)
            older,now = now,2.*cosine*now-older
    c = (G[1:]+G[np.abs(np.arange(modes)-1)])/2
    s = (G[1:]-G[np.abs(np.arange(modes)-1)])/(2j)
    # Integration by parts in the periodic angle avoids subtracting
    # two large, nearly equal Fourier coefficients of the gradient.
    sh = -1j*np.arange(modes)[:,None]*G[:-1]/(r*R)
    return G[:-1],c,s,H,delta,sh


def pairs(g,n,near):
    """Split the same interval along its diagonal. Duffy at common vertices."""
    a,b = np.triu_indices(len(g))
    common = np.zeros(len(a),bool)
    for i,p in enumerate([g.start,g.end]):
        for j,q in enumerate([g.start,g.end]):
            mask = (a!=b)&(p[a]==q[b]).all(1)
            if not mask.any():
                continue
            common |= mask
            x,w = gauss(near)
            u,v = np.meshgrid(x,x)
            jac = (u*np.outer(w,w)).ravel()
            x,y = u.ravel(),(u*v).ravel()
            tests,sources = np.r_[x,y],np.r_[y,x]
            yield a[mask],b[mask],1-tests if i else tests,1-sources if j else sources,np.tile(jac,2)
    x,w = gauss(near)
    u,v = np.meshgrid(x,x)
    jac = (3*u*v**2*np.outer(w,w)).ravel()
    t,y = u.ravel(),(u*(1.-v**3)).ravel()
    yield a[a==b],b[a==b],np.r_[t,y],np.r_[y,t],np.tile(jac,2)
    mask = ~common & (a!=b)
    x,w = gauss(n)
    u,v = np.meshgrid(x,x)
    yield a[mask],b[mask],u.ravel(),v.ravel(),np.outer(w,w).ravel()


def pair_blocks(g,i,j,u,v,w,k,modes,angular):
    """Local [left flux, right flux, azimuthal integral] blocks."""
    size = len(i)
    def generator(idx,x):
        span = len(x)
        period = lambda a: np.repeat(a,span)
        y = g.start[idx,None,:]+(g.end[idx,None,:]-g.start[idx,None,:])*x[:,None]
        h = period(g.length[idx])
        a,b = g.tangent[idx].T
        r,z = y.reshape(-1,2).T
        return r,z,period(a),period(b),h,[np.tile(1.-x,size),np.tile(x,size),r/h]
    r,z,a,b,h,ti = generator(i,u)
    R,Z,A,B,H,tj = generator(j,v)
    dr,dz = r-R,z-Z
    G,c,s,grad,dc,ds = ring_kernel(r,R,dz,k,modes,angular)
    vv = [[a*A*c+b*B*G,-a*s],[A*s,c]]
    # Cancel the singular normal component analytically when the
    # two nodes lie on the very same straight generator.
    same = np.repeat(i==j,len(w))
    di = np.where(same,0.,b*dr-a*dz)
    dj = np.where(same,0.,A*dz-B*dr)
    tt = A*di+R*(b*A-a*B)
    kk = [[tt*ds,di*grad+(b*r-a*dz)*dc],
          [dj*grad+(A*dz+B*R)*dc,-dz*ds]]
    deriv = [-1.,1.,1j*np.arange(modes)[:,None]]
    T = np.empty((modes,size,3,3),complex)
    K = np.empty_like(T)
    weight = np.tile(w,size)
    for l in range(3):
        for m in range(3):
            row,col = int(l==2),int(m==2)
            mult = weight*h*H*ti[l]*tj[m]
            zeta = 1j*k*mult*vv[row][col]-(1j/k)*np.conj(deriv[l])*deriv[m]*weight*G
            curl = mult*kk[row][col]
            T[:,:,l,m] = zeta.reshape(modes,size,-1).sum(2)
            K[:,:,l,m] = curl.reshape(modes,size,-1).sum(2)
    return T,K


def matrices(g,k,modes,n,near,angular):
    dof = len(g)*3
    electric = np.empty((modes,len(g),3,len(g),3),complex)
    curl = np.empty_like(electric)
    signs = np.array([1.,1.,-1.])
    parity = np.outer(signs,signs)
    for a,b,u,v,w in pairs(g,n,near):
        batch = max(1,6144//len(w))
        for start in range(0,len(a),batch):
            part = slice(start,start+batch)
            i,j = a[part],b[part]
            t,x = pair_blocks(g,i,j,u,v,w,k,modes,angular)
            # Transpose symmetry connects modes m and -m. Meridional
            # reflection reverses azimuthal and axial-vector components.
            electric[:,i,:,j,:] = t.transpose(1,0,2,3)
            curl[:,i,:,j,:] = x.transpose(1,0,2,3)
            electric[:,j,:,i,:] = t.transpose(1,0,3,2)*parity
            curl[:,j,:,i,:] = -x.transpose(1,0,3,2)*parity
    return electric.reshape(modes,dof,dof),curl.reshape(modes,dof,dof)


def loads(g):
    u,w = gauss(16)
    h = g.length
    radius = g.start[:,0,None]*(1.-u)+g.end[:,0,None]*u
    gram = np.zeros((len(g),3,3))
    shape = [1.-u,u]
    for i in range(2):
        for j in range(2):
            gram[:,i,j] = h*((shape[i]*shape[j]*w)/radius).sum(1)
    gram[:,2,2] = (radius@w)/h
    twist = np.array([[0.,0.,-.5],[0.,0.,-.5],[.5,.5,0.]])
    coated = (~g.free)&(g.z!=0.)
    zj = np.where(g.free,g.z,0.)
    cross = np.zeros_like(zj)
    zm = np.zeros_like(zj)
    z = g.z[coated]
    auxiliary = z+.25*abs(z)
    zj[coated] = z*auxiliary/(auxiliary+z)
    cross[coated] = .5-auxiliary/(auxiliary+z)
    zm[coated] = -1./(auxiliary+z)
    index = np.arange(len(g))
    def diagonal(m,weight):
        x = np.zeros((len(g),3,len(g),3),complex)
        x[index,:,index,:] = weight[:,None,None]*m
        return x.reshape(len(g)*3,-1)
    return diagonal(gram,zj),diagonal(twist,cross),diagonal(gram,zm)


def directional_loads(g,principal):
    """Independent quadrature for meridional and azimuthal principal laws.

    The caller gives principal values in ohms at each quadrature site.
    Carry out the two scalar auxiliary impedances separately. The
    magnetic loads use the reciprocal along the orthogonal direction.
    """
    u,w = gauss(16)
    r,z = (g.start[:,None,:]*(1-u[:,None])+g.end[:,None,:]*u[:,None]).transpose(2,0,1)
    h = g.length[:,None]
    zt,zp = [np.broadcast_to(v,r.shape)/ETA for v in principal(r,z,g.tangent,g.free)]
    skin = (~g.free & (g.z!=0.))[:,None]
    if np.any(((zt==0.)|(zp==0.))!=(g.z==0.)[:,None]):
        raise ValueError("Conducting supports in the profile and tensor law must agree")
    delta = .25*np.sqrt((abs(zt)**2+abs(zp)**2)*.5)
    def test(value):
        y = np.where(skin,1./np.where(skin,delta+2.*value,1.),0.)
        weight = np.where(skin,(value+delta)*y,1.)
        return value*weight,np.where(skin,.5-weight,0.),-y
    et,ct,mt = test(zt)
    ep,cp,mp = test(zp)
    index = np.arange(len(g))
    def local():
        return np.zeros((len(g),3,len(g),3),complex)
    e,c,d = local(),local(),local()
    for i,first in enumerate([1.-u,u]):
        for j,second in enumerate([1.-u,u]):
            tt = h*first*second*w/r
            e[index,i,index,j] = np.sum(et*tt,axis=1)
            d[index,i,index,j] = np.sum(mp*tt,axis=1)
        c[index,i,index,2] = -np.sum(ct*first*w,axis=1)
        c[index,2,index,i] = np.sum(cp*first*w,axis=1)
    e[index,2,index,2] = np.sum(ep*w*r/h,axis=1)
    d[index,2,index,2] = np.sum(mt*w*r/h,axis=1)
    return tuple(v.reshape(3*len(g),-1) for v in (e,c,d))


def illuminate(g,k,m,theta):
    """Fourier coefficients of the incident electric field for VV and HH."""
    u,w = gauss(8)
    radius,z = (g.start[:,None,:]*(1.-u[:,None])+g.end[:,None,:]*u[:,None]).transpose(2,0,1)
    ca,sa = np.cos(np.deg2rad(theta)),np.sin(np.deg2rad(theta))
    prop = w[None,:,None]*np.exp(1j*k*z[:,:,None]*ca)
    a,b = g.tangent.T[:,:,None,None]
    y = k*radius[:,:,None]*sa
    def mode(n):
        return (1j**n)*jv(n,y)
    low,base,high = mode(m-1),mode(m),mode(m+1)
    c,s = (low+high)/2,(low-high)/(2j)
    et = np.stack([a*ca*c-b*sa*base,a*s],axis=-1)
    ep = np.stack([-ca*s,c],axis=-1)
    output = np.empty((len(g),3,len(theta),2),complex)
    for j,t in enumerate((1.-u,u)):
        output[:,j] = g.length[:,None,None]*np.einsum('nqx,nqxp,q->nxp',prop,et,t)
    output[:,2] = np.einsum('nqx,nqxp,nq->nxp',prop,ep,radius)
    return output.reshape(3*len(g),-1)


def backscatter(geometry,ghz,theta,*,per_wave=18,grading=3,modes=11,order=5,
                near=10,angular=26,bridge=False,principal=None):
    """Return complex VV and HH, plus the order and solve diagnostics."""
    wavelength = C/(ghz*1.e9)
    k = 2*np.pi/wavelength
    g = divide(geometry,wavelength/per_wave,grading)
    j,m = mapping(g,False),mapping(g,True,bridge=bridge)
    t,c = matrices(g,k,modes,order,near,angular)
    l,r,d = loads(g) if principal is None else directional_loads(g,principal)
    def restrict(test,mat,source):
        return (source.T@(test.T@mat).T).T
    def excitation(field):
        e = j.T@field
        if m.shape[1]==0:
            return e
        h = (m.T@field).reshape(m.shape[1],-1,2)
        return np.vstack([e,(h[:,:,::-1]*[1.,-1.]).reshape(m.shape[1],-1)])
    def matrix(n):
        z = restrict(j,t[n]+l,j)
        if m.shape[1]==0:
            return z
        return np.block([[z,restrict(j,c[n]+r,m)],
                         [restrict(m,c[n]+r.T,j),restrict(m,d-t[n],m)]])
    output = np.zeros((len(theta),2),complex)
    residual = last = 0.
    for n in range(modes):
        Z = matrix(n)
        b = excitation(illuminate(g,k,n,theta))
        w = excitation(illuminate(g,k,-n,theta)) if n else b
        x = solve(Z,b)
        residual = max(residual,float(np.linalg.norm(Z@x-b)/max(1.e-80,np.linalg.norm(b))))
        part = -1j*k*(1. if n else .5)*np.sum(w*x,axis=0).reshape(len(theta),2)
        last = float(np.max(abs(part)))
        output += part
    return output,dict(elements=len(g),rank=len(Z),relative_residual=residual,
                       last_relative=last/float(abs(output).max()))
