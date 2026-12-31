"""Slow independent trace operator and radiation check on a supplied closed mesh.

There is no native library, symmetry, reduction or remeshing on this path.
The curl integral separates the static solid-angle/edge-log term. Integrate
the bounded dynamic remainder directly in both variables instead of
differentiating the production power recurrence.
"""
import numpy as np
from scipy.linalg import solve

from .reference import incidence, incident, matrix, rules, ETA


def unit_normal(t):
    c = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    a = np.linalg.norm(c,axis=1)
    return c/a[:,None],a*.5


def gradient(x,t,k,source_order):
    """Mean source integral of grad_x exp(-ikR)/R over a panel."""
    normal,area = unit_normal(t)
    v = t[:,None,:,:]-x[:,:,None,:]
    edge = np.roll(t,-1,axis=1)-t
    length = np.linalg.norm(edge,axis=2)
    outward = np.cross(edge/length[:,:,None], normal[:,None,:])
    r = np.linalg.norm(v,axis=3)
    perimeter = r+np.roll(r,-1,axis=2)
    ratio = length[:,None,:]/perimeter
    line = 2*np.arctanh(np.minimum(ratio, np.nextafter(1.,0.)))
    horizontal = -line@outward
    # Signed area of the spherical triangle with unit vertex directions.
    u = v/r[:,:,:,None]
    triple = np.einsum('bqi,bqi->bq',u[:,:,0],np.cross(u[:,:,1],u[:,:,2]))
    den = 1.+(u*np.roll(u,-1,axis=2)).sum((2,3))
    omega = 2*np.arctan2(triple, den)
    static = horizontal+normal[:,None]*omega[:,:,None]
    q,w = rules(source_order)
    d = x[:,:,None,:]-(q@t)[:,None,:,:]
    dist = np.linalg.norm(d,axis=3)
    z = -1j*k*dist
    # Expm1 avoids cancellation of the constant. The remainder is O(z²).
    regular = (np.expm1(z)*(z-1.)+z)/dist**3
    dynamic = np.einsum('bqv,bqvd,v->bqd',regular,d,w)
    return static/area[:,None,None]+dynamic


def curl(t,k,order=7,rotated=False):
    """K tests grad G cross current. Rotated tests are f cross normal."""
    normal,_ = unit_normal(t)
    a = incidence(t)
    i,j = np.where(~np.eye(len(t),dtype=bool)) if rotated else np.triu_indices(len(t),1)
    q,w = rules(order,grade=True)
    w /= w.sum()
    z = np.zeros((len(t),3,len(t),3),complex)
    def pairs(i,j):
        x = q@t[i]
        g = gradient(x,t[j],k,order+1)
        left = x[:,:,None,:]-t[i,None,:,:]
        if rotated:
            left = np.cross(left,normal[i,None,None,:])
        # Source displacement parallel to grad G drops out of the curl.
        right = np.cross(g[:,:,None,:],x[:,:,None,:]-t[j,None,:,:])
        return np.einsum('bqau,bqdu,q->bad',left,right,w)/(16*np.pi)
    for block in range(0,len(i),12):
        s = slice(block,block+12)
        v = pairs(i[s],j[s])
        if not rotated:
            v = (v+pairs(j[s],i[s]).transpose(0,2,1))*.5
            z[j[s],:,i[s],:] = v.transpose(0,2,1)
        z[i[s],:,j[s],:] = v
    return a.T@z.reshape(3*len(t),-1)@a


def masses(t):
    normal,area = unit_normal(t)
    q,w = rules(3)
    y = (q@t)[:,:,None,:]-t[:,None,:,:]
    a = incidence(t).toarray().reshape(len(t),3,-1)
    tests = np.einsum('bqai,ban->bqni',y,a)
    def mass(right):
        return np.einsum('bqni,bqmi,b,q->nm',tests,right,.25/area,w,optimize=True)
    return mass(tests),mass(np.cross(normal[:,None,None,:],tests))


def fields(t,k,r,pol,*,eps=None,mu=1.,impedance=None,share=0.,damping=.25,order=7):
    """All four copolar and cross-polar monostatic traces, test mesh in meters."""
    a = incidence(t)
    x = np.repeat(r,2,axis=0)
    p = pol.reshape(-1,3)
    h = np.cross(p,x)
    e = a.T@incident(t,k,x,p,n=order)
    z = matrix(t,k,order=order,far=order)
    b,w = e,e
    if eps is not None or impedance is not None:
        c = curl(t,k,order)
        d = -z
        rotation = 0.
        if eps is not None:
            k1 = k*np.sqrt(complex(eps*mu))
            if k1.imag>0:
                k1 = -k1
            inner = matrix(t,k1,order=order,far=order)
            z = z+inner*(k*mu/k1)
            d = d-inner*(k*eps/k1)
            c += curl(t,k1,order)
        else:
            gram,twist = masses(t)
            zeta = impedance/ETA
            internal = zeta+damping*abs(zeta)
            weight = internal/(zeta+internal)
            rotation = (.5-weight)*twist
            z = z+zeta*weight*gram
            d = d-gram/(zeta+internal)
        z = np.block([[z,c+rotation],[c-rotation,d]])
        b = w = np.vstack([e,-a.T@incident(t,k,x,h,n=order)])
    elif share:
        gram,_ = masses(t)
        normal,_ = unit_normal(t)
        q,wts = rules(order)
        samples = q@t
        phase = np.exp(1j*k*samples@x.T)
        tests = np.cross(samples[:,:,None]-t[:,None],normal[:,None,None])
        rhs = np.einsum('bqai,bqn,q,ni->ban',tests,phase,wts,h,optimize=True)
        b = (1-share)*e+share*a.T@rhs.reshape(-1,len(x))*.5
        z = (1-share)*z+share*(gram/2-curl(t,k,order,rotated=True))
    sol = solve(z,b)
    return -1j*k/(4*np.pi)*np.einsum('nli,nlj->lij',w.reshape(len(z),-1,2),sol.reshape(len(z),-1,2))
