"""High-degree reference for spheres centered on the z axis.

Conserve azimuthal order in translation. Integrate the incident plane wave
analytically around each latitude by Jacobi-Anger expansion. This avoids
the full two-dimensional translation matrix in checks.multipoles and lets
the degree grow independently of the incident azimuthal bandwidth.
"""
from __future__ import annotations
import numpy as np
from scipy import linalg,special
from .multipoles import radial,ETA,C0,looks_of


class Meridian:
    """Unit vector spherical harmonics at phi=0 in Cartesian components."""
    def __init__(self,n,degree):
        self.n = n
        self.l = np.arange(1,degree+1)
        self.yn = {}

    def scalar(self,m):
        if m<0:
            return (-1)**m*self.scalar(-m)
        if m not in self.yn:
            l = self.l
            keep = l>=m
            a = np.zeros((len(self.n),len(l)))
            scale = np.sqrt((2*l[keep]+1)/(4*np.pi))*np.exp(
                .5*(special.gammaln(l[keep]-m+1)-special.gammaln(l[keep]+m+1)))
            a[:,keep] = special.lpmv(m,l[keep],self.n[:,2,None])*scale
            self.yn[m] = a
        return self.yn[m]

    def vectors(self,m):
        # Start at max(1,|m|). Raising and lowering operators avoid
        # division by sin(theta), including the two axial looks.
        first = max(abs(m)-1,0)
        l = self.l[first:]
        y = self.scalar(m)[:,first:]
        up = self.scalar(m+1)[:,first:]*np.sqrt((l-m)*(l+m+1.))
        down = self.scalar(m-1)[:,first:]*np.sqrt((l+m)*(l-m+1.))
        x = np.stack([.5j*(up+down),.5*(up-down),1j*y*m],axis=1)/np.sqrt(l*(l+1.))
        s = np.cross(x,self.n[:,:,None],axisa=1,axisb=1,axisc=1)
        return y,x,s


def response(ball,k,degree):
    """Logarithmic derivatives, with small regular traces normalized out."""
    if ball.medium is None and ball.impedance==0:
        return -np.ones((2,degree))
    a = k*ball.radius
    j,dj = radial(degree,a,False)
    h,dh = radial(degree,a,True)
    if ball.medium is None:
        z = ball.impedance/ETA
        te = -(1.+1j*z*dj/j)/(1.+1j*z*dh/h)
        tm = -(1.-1j*z*j/dj)/(1.-1j*z*h/dh)
    else:
        eps,mu = ball.medium
        index = np.sqrt(complex(eps*mu))
        u,du = radial(degree,index*a,False)
        rate = index/mu
        te = -(dj/j-rate*du/u)/(dh/h-rate*du/u)
        tm = -(j/dj-rate*u/du)/(h/dh-rate*u/du)
    return np.stack([te,tm])


def incident(center,radius,k,n,directions,pol):
    """Integrate exp(j k r.x) Rz(-phi) pol exp(-j m phi) in longitude."""
    phase = np.exp(1j*k*(center+radius*n[:,2,None])*directions[:,2])
    t = radius*k*n[:,0,None]*directions[:,0]
    table = {}
    def b(m):
        m = abs(m)
        if m not in table:
            table[m] = (1j**m)*special.jv(m,t)*phase
        return table[m]
    def mode(m):
        c = .5*(b(m-1)+b(m+1))[:,:,None]
        s = -.5j*(b(m-1)-b(m+1))[:,:,None]
        x,y,z = pol.transpose(2,0,1)
        h = b(m)[:,:,None]*z
        a = np.stack([c*x+s*y,c*y-s*x,h],axis=1)
        return a.reshape(3*len(n),-1)
    return mode


def fields(balls,ghz,az,el,degree=24,band=9,extra=0,rotation=None):
    if not 1<=band<=degree<=112 or any(tuple(b.center[:2])!=(0.,0.) for b in balls):
        raise ValueError("Use axial spheres and 1 <= band <= degree <= 112")
    k = 2.e9*np.pi*ghz/C0
    r,v,h = looks_of(np.asarray(az),np.asarray(el))
    pol = np.stack([v,h],axis=1)
    if rotation is not None:
        r,pol = r@rotation,pol@rotation
    # A common rotation of transmitter and receiver about z leaves
    # the bistatic operator invariant. Each monostatic look can use phi=0.
    phi = np.arctan2(r[:,1],r[:,0])
    c,s = np.cos(phi)[:,None],np.sin(phi)[:,None]
    x,y,z = pol.transpose(2,0,1)
    pol = np.stack([c*x+s*y,c*y-s*x,z],axis=2)
    r = np.stack([np.hypot(r[:,0],r[:,1]),np.zeros(len(r)),np.clip(r[:,2],-1.,1.)],axis=1)
    t,w = np.polynomial.legendre.leggauss(2*degree+12+extra)
    n = np.column_stack([np.sqrt(1.-t**2),np.zeros(len(t)),t])
    surface,sky = Meridian(n,degree),Meridian(r,degree)
    scale = np.arange(1,degree+1)
    resp,send,far = [],[],[]
    links = {}
    for i,target in enumerate(balls):
        co = target.center[2]
        resp.append(response(target,k,degree))
        send.append(incident(co,target.radius,k,n,r,pol))
        h,d = radial(degree,k*target.radius,True)
        far.append(np.r_[(1j)**(scale+1)/(k*h),(1j)**scale/(k*d)].reshape(2,degree))
        for j,src in enumerate(balls):
            if i==j:
                continue
            if abs(co-src.center[2])<=target.radius+src.radius:
                raise ValueError("Spheres must have a nonzero air gap")
            offset = target.radius*n
            offset[:,2] += co-src.center[2]
            length = np.linalg.norm(offset,axis=1)
            rho = k*length
            normal = offset/length[:,None]
            a,b = radial(degree,k*src.radius,True)
            f,g = radial(degree,rho,True)
            links[i,j] = (Meridian(normal,degree),f/a,g/b,
                          f/b*np.sqrt(scale*(scale+1))/rho[:,None])
    out = np.zeros((len(r),2,2),complex)
    for m in range(-band,band+1):
        start = max(0,abs(m)-1)
        size = 2*(degree-start)
        _,x,s = surface.vectors(m)
        trace = np.concatenate([x,s],axis=2)
        project = (trace.conj()*(2*np.pi*w[:,None,None])).reshape(-1,size).T.copy()
        sections = [slice(i*size,(i+1)*size) for i in range(len(balls))]
        matrix = np.eye(size*len(balls),dtype=complex)
        rhs = np.empty((len(matrix),len(r)*2),complex)
        for i,sl in enumerate(sections):
            p = project*resp[i][:,start:].reshape(-1,1)
            rhs[sl] = p@send[i](m)
            for j,sj in enumerate(sections):
                if i==j:
                    continue
                view,te,tm,normal = links[i,j]
                y,x,s = view.vectors(m)
                x *= te[:,None,start:]
                s *= tm[:,None,start:]
                s += (y*normal[:,start:])[:,None,:]*view.n[:,:,None]
                radiated = np.concatenate([x,s],axis=2).reshape(-1,size)
                matrix[sl,sj] = -(p@radiated)
        coef = linalg.solve(matrix,rhs)
        _,x,s = sky.vectors(m)
        receive = pol@np.concatenate([x,s],axis=2)
        for i,sl in enumerate(sections):
            u = (far[i][:,start:].reshape(-1,1)*coef[sl]).reshape(size,-1,2)
            factor = np.exp(1j*k*r[:,2]*balls[i].center[2])
            out += factor[:,None,None]*np.einsum('lpm,mlq->lpq',receive,u)
    if not np.isfinite(out).all():
        raise ValueError("Check spherical function normalization at this degree")
    return out[:,[0,1,0,1],[0,1,1,0]]
