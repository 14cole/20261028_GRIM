"""High-precision independent radial coefficient audit at small k times a.

Only re-creating this control requires mpmath. The field and report use
the saved coefficients with the existing double angular expansion.
"""
from argparse import ArgumentParser
from functools import lru_cache
from time import perf_counter

import numpy as np

from .dual_series import CASES, LAYERS, MEDIA, R, pack, report
from .tensor_reference import pattern
from .long_wave import directions


SAMPLES = [(kind,2.e-8) for kind in CASES]+[
    ('solid',.2),('solid',2.e-10),('weak',.02),('matched',.02),
    ('shell',.2),('shell',2.e-10)]


def evaluate(kind,x,degree,precision):
    import mpmath as mp
    with mp.workdps(precision):
        k = mp.mpf(x)/R
        @lru_cache(None)
        def functions(z,j):
            scale = mp.sqrt(mp.pi*z/2)
            order = j+mp.mpf('.5')
            return scale*mp.besselj(order,z),scale*mp.bessely(order,z)

        def matrix(r,properties,j,which):
            e,m = map(mp.mpc,properties)
            index = mp.sqrt(e*m)
            z = index*r*k
            p = index/(e,m)[which]
            u,v = functions(z,j)
            a,b = functions(z,j-1)
            return u,v,p*(a-j*u/z),p*(b-j*v/z)

        def match(j,which):
            if kind in MEDIA:
                u,_,v,_ = matrix(R,MEDIA[kind],j,which)
            else:
                # Match the tangential components at each concentric
                # interface. The determinant common to both cancels.
                u,v = ((1,0),(0,1))[which]
                r = .08
                for outer,e,m in LAYERS[kind]:
                    a,b,c,d = matrix(r,(e,m),j,which)
                    left,right = d*u-b*v,a*v-c*u
                    a,b,c,d = matrix(outer,(e,m),j,which)
                    u,v = a*left+b*right,c*left+d*right
                    r = outer
            a,b,c,d = matrix(R,(1,1),j,which)
            return complex((a*v-c*u)/((a-1j*b)*v-(c-1j*d)*u))

        return np.array([[match(j,which) for j in range(1,degree+1)]
                         for which in (0,1)])


def field(coeff,x,mono=False):
    az,el,tx = directions(mono)
    return pattern(coeff,x/R,np.repeat(az,len(el)),np.tile(el,len(az)),tx)


def cartesian(coeff,x,mono=False):
    """Assemble multipoles with the leading dipoles projected directly.

    The usual parallel/perpendicular sum can cancel two order-one
    angular factors when a receive vector is perpendicular to the
    incident polarization. Keep dot products exact at that zero.
    """
    from .tensor_reference import CENTER, looks_of
    az,el,tx = directions(mono)
    r,v,h = looks_of(np.repeat(az,len(el)),np.tile(el,len(az)))
    rx = np.stack([v,h],axis=1)
    send,src = r,rx
    if tx is not None:
        send,v,h = looks_of(np.array([tx[0]]),np.array([tx[1]]))
        src = np.stack([v,h],axis=1)
    inc = -send

    def dot(a,b):
        return a@b.transpose(0,2,1)
    electric = dot(rx,src)
    magnetic = dot(np.cross(rx,r[:,None]),np.cross(src,inc[:,None]))
    c = np.clip(np.sum(r*inc,axis=1),-1.,1.)[:,None,None]
    normal = np.cross(inc,r)
    length = np.linalg.norm(normal,axis=1,keepdims=True)
    normal /= np.where(length>1.e-12,length,1.)
    normal[length[:,0]<=1.e-12] = 0.
    def dyad(left,right):
        return (rx@left[:,:,None])@(right[:,None,:]@src.transpose(0,2,1))
    s = dyad(normal,normal)
    p = dyad(np.cross(normal,r),np.cross(normal,inc))
    prev,pi = np.zeros_like(c),np.ones_like(c)
    total = np.zeros(electric.shape,complex)
    for j,(a,b) in enumerate(zip(*coeff,strict=True),1):
        residual = (j-1)*c*pi-(j+1)*prev
        weight = (2*j+1)/(j*(j+1))
        total += weight*((a*electric+b*magnetic)*pi+residual*(a*p+b*s))
        prev,pi = pi,((2*j+1)*c*pi-(j+1)*prev)/j
    k = x/R
    total *= (np.exp(1j*k*((send+r)@CENTER))/(1j*k))[:,None,None]
    return total[:,[0,1,0,1],[0,1,1,0]]


def run():
    import mpmath as mp
    for kind,x in SAMPLES:
        start = perf_counter()
        coarse = evaluate(kind,x,10,60)
        fine = evaluate(kind,x,14,90)
        test,ref = field(coarse,x),field(fine,x)
        change = float(abs(test-ref).max()/abs(ref).max())
        if not change<2.e-14:
            raise ValueError('Radial precision check failed')
        report('radial_precision',start,kind=kind,ka=x,mpmath=mp.__version__,
               degree=fine.shape[1],digits=90,coefficients=pack(fine),
               angular_change=change,lower=pack(coarse))


if __name__ == '__main__':
    ArgumentParser(description=__doc__).parse_args()
    run()
