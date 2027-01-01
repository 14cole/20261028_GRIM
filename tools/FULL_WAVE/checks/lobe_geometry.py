"""Detect noncircular geometry with repeated lobes and meridian mirrors."""
from dataclasses import dataclass,replace
from math import pi

import numpy as np

from fullwave.native import project
from fullwave.topology import check,norm


@dataclass
class Wedge:
    center: np.ndarray
    axis: int
    count: int
    phase: float
    error: float = 0.

    @property
    def order(self):
        return self.count*2

    @property
    def pair(self):
        return (self.axis+1)%3,(self.axis+2)%3

    def rotation(self,turn=1):
        u,v = self.pair
        a = 2.*pi*turn/self.count
        r = np.eye(3)
        r[u,u] = r[v,v] = np.cos(a)
        r[v,u],r[u,v] = np.sin(a),-np.sin(a)
        return r

    def planes(self):
        u,v = self.pair
        for direction,a in [(1.,self.phase),(-1.,self.phase+pi/self.count)]:
            n = np.zeros(3)
            n[u],n[v] = -direction*np.sin(a),direction*np.cos(a)
            yield n

    def reflection(self):
        n = next(self.planes())
        return np.eye(3)-2.*np.outer(n,n)

    def transforms(self):
        reflection = self.reflection()
        for turn in range(self.count):
            r = self.rotation(turn)
            yield r
            yield r@reflection


def _harmonics(t,weights,axis,maximum,cancel):
    """Integrate powers of the complex transverse position on flat triangles.

    The normalized integral of degree q is the complete homogeneous
    polynomial in the three vertex positions divided by (q+1)(q+2)/2.
    Use the generating function 1/prod(1-z_i s) and retain three terms.
    """
    u,v = (axis+1)%3,(axis+2)%3
    radius = np.hypot(t[:,:,u],t[:,:,v]).max()
    value = np.zeros(maximum+1,complex)
    mass = np.zeros(maximum+1)
    if radius==0.:
        return value,mass
    for i in range(0,len(t),8192):
        check(cancel)
        sl = slice(i,i+8192)
        z = (t[sl,:,u]+1j*t[sl,:,v])/radius
        a,b,c = z.T
        p,q,s = a+b+c,-(a*b+a*c+b*c),a*b*c
        factor = abs(z).max(1)
        w = weights[sl]
        h,j,k = np.ones(len(a)),0.,0.
        m = 1.
        for n in range(1,maximum+1):
            h,j,k = p*h+q*j+s*k,h,j
            m = factor*m
            value[n] += (w@h)*(2./((n+1)*(n+2)))
            mass[n] += w@m
    return value,mass


def _check(wedge,t,labels,size,cancel):
    """Reject a proposed group unless generators preserve every labeled patch."""
    tol = size*1.e-8
    u,v = wedge.pair
    # A surface in a mirror plane would be lost or doubled at replication.
    r = t.mean(axis=1)
    spacing = pi/wedge.count
    a = np.arctan2(r[:,v],r[:,u])-wedge.phase
    meridian = wedge.phase+spacing*np.rint(a/spacing)
    z = t[:,:,v]*np.cos(meridian[:,None])-t[:,:,u]*np.sin(meridian[:,None])
    if (abs(z).max(axis=1)<size*4.e-10).any():
        return None
    error = 0.
    for code in np.unique(labels):
        check(cancel)
        part = t[labels==code]
        for transform in (wedge.rotation(),wedge.reflection()):
            for lo in [-1,*range(0,len(part),4096)]:
                check(cancel)
                if lo<0:
                    x = part[np.linspace(0,len(part)-1,min(53,len(part)),dtype=int)].mean(axis=1)
                else:
                    p = part[lo:lo+4096]
                    x = np.vstack([p.reshape(-1,3),p.mean(axis=1),
                                   (.5*(p+np.roll(p,1,axis=1))).reshape(-1,3)])
                y = x@transform.T
                d = norm(project(part,y)[0]-y).max()
                if not d<=tol:
                    return None
                error = max(error,float(d))
    return replace(wedge,error=error)


def detect(mesh,cancel=None,*,maximum=32):
    """Try the largest consistent transverse harmonic in the working frame."""
    check(cancel)
    if not 3<=maximum<=32:
        raise ValueError('Select a dihedral search order from 3 through 32')
    t = mesh.triangles
    area = norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    weights = area/area.sum()
    center = np.einsum('i,ij->j',weights,t.mean(axis=1))
    t -= center
    moment = np.einsum('i,ijk,ijl->kl',weights,t,t)
    q = t.sum(axis=1)
    moment += (q.T*weights)@q
    proposals = []
    for axis in range(3):
        u,v = (axis+1)%3,(axis+2)%3
        tolerance = np.trace(moment)*1.e-7
        if (abs(moment[u,u]-moment[v,v])>tolerance or
                np.max(abs(moment-np.diag(np.diag(moment))))>tolerance):
            continue
        value,mass = _harmonics(t,weights,axis,maximum,cancel)
        for count in range(maximum,2,-1):
            if abs(value[count])<max(1.e-30,2.e-6*mass[count]):
                continue
            proposals.append(Wedge(center,axis,count,float(np.angle(value[count])/count)))
    for candidate in sorted(proposals,key=lambda w:-w.count):
        test = _check(candidate,t,mesh.block,mesh.size,cancel)
        if test is not None:
            return test
    return None



def project_group(mesh,wedge,cancel=None):
    """Restore all stabilizers after welding, including points on the axis."""
    from scipy.spatial import cKDTree
    check(cancel)
    x = mesh.points-wedge.center
    tree = cKDTree(x)
    total = np.zeros_like(x)
    tolerance = 1.e-9*mesh.size
    for r in wedge.transforms():
        check(cancel)
        d,perm = tree.query(x@r.T)
        if d.max()>tolerance or len(np.unique(perm))!=len(x):
            raise ValueError('Could not restore every rotated vertex after welding')
        total += x[perm]@r
    points = wedge.center+total/wedge.order
    return replace(mesh,points=points)

