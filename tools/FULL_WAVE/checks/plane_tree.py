"""Single-level diagonal plane-wave FMM for the closed PEC combined equation.

A benchmark of complete right-preconditioned block iteration. Each group
owns the *entire* support of each of its RWG currents. Touching or close
supports go through direct integration, including the magnetic jump.
"""
from __future__ import annotations
import numpy as np
from scipy import linalg,special

from fullwave.assembly import waves
from fullwave.files import frame


def nodes(order):
    t,w = np.polynomial.legendre.leggauss(order+1)
    m = 2*order+2
    r,pol = frame(np.tile(np.arange(m)*360./m,len(t)),
                  np.repeat(np.rad2deg(np.arcsin(t)),m))
    return r,pol,np.repeat(w/(2*m),m)


def translate(k,delta,r,weights,order):
    # Outgoing h_l^(2) for positive time phases. The electric equation
    # contributes jk and the Green function contributes -jk/(4 pi).
    dist = np.linalg.norm(delta)
    ell = np.arange(order+1)
    h = special.spherical_jn(ell,k*dist)-1j*special.spherical_yn(ell,k*dist)
    coeff = (2*ell+1)*(-1j)**ell*h
    value = np.polynomial.legendre.legval(r@(delta/dist),coeff)
    return np.repeat(weights*(k*k/(4*np.pi))*value,2)


def neighborhood(operator,partition,separation=1.8):
    radii = []
    for ids,origin in partition:
        a = operator.map[:,ids]
        faces = np.unique(a.nonzero()[0]//3)
        radii.append(np.linalg.norm(operator.t[faces]-origin,axis=2).max())
    direct = {(i,j) for i,(_,x) in enumerate(partition) for j,(_,y) in enumerate(partition)
              if np.linalg.norm(x-y)<=separation*(radii[i]+radii[j])}
    return radii,direct


class FMM:
    def __init__(self,mesh,operator,partition,order,threads=1,separation=1.8):
        self.ids = [np.asarray(g[0],int) for g in partition]
        centers = np.asarray([g[1] for g in partition])
        np.testing.assert_array_equal(np.sort(np.concatenate(self.ids)),np.arange(operator.size))
        radii,direct = neighborhood(operator,partition,separation)
        self.receive = []
        self.source = []
        self.near = {}
        self.far = {}
        r,pol,weights = nodes(order)
        k = operator.k0
        for ids,origin in zip(self.ids,centers):
            a = operator.map[:,ids]
            # Negating direction without changing either polarization
            # reverses the sign of the spatial phase and of h incident.
            b,w = waves(mesh,a,k,-r,pol,share=operator.share,threads=threads)
            phase = np.repeat(np.exp(1j*k*(r@origin)),2)
            self.receive.append(b*phase)
            self.source.append((w*phase).conj().T)
        for i,(a,x) in enumerate(zip(self.ids,centers)):
            near = []
            for j,(b,y) in enumerate(zip(self.ids,centers)):
                if (i,j) in direct:
                    near.append(j)
                else:
                    self.far[i,j] = translate(k,x-y,r,weights,order)
            ids = np.concatenate([self.ids[j] for j in near])
            values = operator.submatrix(a,ids,threads=threads)
            begin = 0
            for j in near:
                end = begin+len(self.ids[j])
                self.near[i,j] = values[:,begin:end]
                begin = end
        self.radius = float(max(radii))
        self.n = operator.size
        self.bytes = sum(v.nbytes for v in [*self.near.values(),*self.far.values(),
                                            *self.source,*self.receive])
        self.direct = sum(v.size for v in self.near.values())

    def diagonal(self):
        return [self.near[i,i] for i in range(len(self.ids))]

    def apply(self,x):
        parts = [x[ids] for ids in self.ids]
        b = [s@p for s,p in zip(self.source,parts)]
        d = [np.zeros_like(p) for p in b]
        for (i,j),t in self.far.items():
            d[i] += t[:,None]*b[j]
        y = [q@t for q,t in zip(self.receive,d)]
        for (i,j),mat in self.near.items():
            y[i] += mat@parts[j]
        out = np.empty_like(x)
        for ids,values in zip(self.ids,y):
            out[ids] = values
        return out


class Jacobi:
    def __init__(self,groups,blocks):
        self.groups = groups
        self.lu = [linalg.lu_factor(a,check_finite=False) for a in blocks]
        self.bytes = sum(l.nbytes+p.nbytes for l,p in self.lu)

    def __call__(self,x):
        z = np.empty_like(x)
        for ids,factor in zip(self.groups,self.lu):
            z[ids] = linalg.lu_solve(factor,x[ids],check_finite=False)
        return z


def relative(d,b):
    return float(np.max(np.linalg.norm(d,axis=0)/np.maximum(1.e-100,np.linalg.norm(b,axis=0))))


def gmres(apply,right,b,tol=1.e-7,maxiter=32):
    """Block Arnoldi with deflation, two orthogonalizations and a full column check."""
    if not b.any():
        return np.zeros_like(b),0,0.
    def basis(w):
        # QR followed by a small SVD avoids near-dependent illumination
        # columns corrupting the least squares problem.
        q,r = linalg.qr(w,mode='economic',check_finite=False)
        u,s,vh = linalg.svd(r,full_matrices=False,check_finite=False)
        keep = s>max(1.e-14,s[0]*1.e-12)
        return q@u[:,keep],s[keep,None]*vh[keep]
    q,initial = basis(b)
    v = [q]
    images = []
    nr = len(initial)
    h = np.zeros(((maxiter+1)*b.shape[1],maxiter*b.shape[1]),complex)
    rhs = np.zeros((len(h),b.shape[1]),complex)
    rhs[:nr] = initial
    nc = 0
    for j in range(maxiter):
        images.append(right(v[-1]))
        w = apply(images[-1])
        active = slice(nc,nc+w.shape[1])
        nc = active.stop
        for _ in range(2):
            start = 0
            for prev in v:
                sl = slice(start,start+prev.shape[1])
                c = prev.conj().T@w
                h[sl,active] += c
                w -= prev@c
                start = sl.stop
        q,r = basis(w)
        h[nr:nr+len(r),active] = r
        nr += len(r)
        v.append(q)
        small = h[:nr,:nc]
        coeff = linalg.lstsq(small,rhs[:nr],lapack_driver='gelsy',check_finite=False)[0]
        est = relative(small@coeff-rhs[:nr],rhs[:nr])
        if est<=tol or not len(r) or j+1==maxiter:
            x = np.hstack(images)@coeff
            actual = relative(apply(x)-b,b)
            if actual<=tol or not len(r) or j+1==maxiter:
                return x,j+1,actual


class NearFactor:
    """Block Gaussian elimination of the actual graph of direct neighbors.

    Retain D_i (as pivoted LU), the unnormalized elimination coefficients
    A_ji and D_i^-1 A_ij. Store new blocks introduced by elimination as
    they appear. Pivot only within a diagonal block.
    """
    def __init__(self,groups,near):
        self.groups = groups
        active = dict(near)
        self.factors = []
        self.bytes = 0
        self.extra = 0
        count = len(groups)
        for k in range(count):
            d = linalg.lu_factor(active.pop((k,k)),check_finite=False)
            self.bytes += sum(a.nbytes for a in d)
            left,right = {},{}
            for j in range(k+1,count):
                if (j,k) in active:
                    left[j] = active.pop((j,k))
                if (k,j) in active:
                    right[j] = linalg.lu_solve(d,active.pop((k,j)),check_finite=False)
            self.bytes += sum(a.nbytes for a in (*left.values(),*right.values()))
            self.factors.append((d,left,right))
            for i,a in left.items():
                for j,b in right.items():
                    if (i,j) in active:
                        active[i,j] = active[i,j]-a@b
                    else:
                        self.extra += 1
                        active[i,j] = -(a@b)

    def __call__(self,b):
        x = [b[g] for g in self.groups]
        for k,(d,left,_) in enumerate(self.factors):
            x[k] = linalg.lu_solve(d,x[k],check_finite=False)
            for j,a in left.items():
                x[j] -= a@x[k]
        for k in reversed(range(len(self.factors))):
            for j,a in self.factors[k][2].items():
                x[k] -= a@x[j]
        out = np.empty_like(b)
        for ids,q in zip(self.groups,x):
            out[ids] = q
        return out
