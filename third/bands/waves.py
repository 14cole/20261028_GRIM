"""Vector spherical wave matching on the original chord faces. No GHOST.
All lengths are multiples of 50 mm. The x-polarized axial wave has H along -y.
Use cosine and sine azimuthal harmonics, retaining four tangential equations
by sampling both x and y polarizations at phi=0. H is in free-space E units.
"""
from radial import sphere, shell, A
from weak import X, MU
import numpy as np
from scipy.special import spherical_jn, spherical_yn, roots_legendre
from scipy.linalg import lstsq
from math import pi
import sys


def fit(x,mu,cut,facets=28,q=None,project=False,scaled=False):
    n = np.arange(1,cut+1,dtype=float)
    smooth = not facets
    count = facets or 28
    q = q or max(3,int(np.ceil(2.5*cut/count)))
    h = pi/count
    center = (np.arange(count)+.5)*h
    t,w = roots_legendre(q)
    side = np.repeat(center,q)
    if smooth:
        angle = side+np.tile(t,count)*h/2
        distance = np.ones_like(side)
        st = np.tile(w,count)*h/2
        side = angle
    else:
        y = np.tile(t,count)*np.sin(h/2)
        angle = side+np.arctan2(y,np.cos(h/2))
        distance = np.hypot(np.cos(h/2),y)
        st = np.tile(w,count)*np.sin(h/2)
    rho,z = np.sin(angle)*distance,np.cos(angle)*distance
    a = np.cos(side)
    tr,tt = np.sin(angle-side)[:,None],np.cos(angle-side)[:,None]
    # pi_n = d P_n(cos theta) / d cos theta. tau_n = d (sin theta pi_n) / d theta.
    sine,cosine = np.sin(angle)[:,None],np.cos(angle)[:,None]
    p = np.zeros((len(angle),cut+1))
    p[:,1] = 1.
    for k in range(2,cut+1):
        p[:,k] = ((2*k-1)*cosine[:,0]*p[:,k-1]-k*p[:,k-2])/(k-1)
    s = p[:,1:]
    tau = n*cosine*s-(n+1)*p[:,:-1]
    def waves(kr,eta,kind):
        u = kr*distance[:,None]
        def wave(f):
            # Above degree 96, remove the large factorial from each mode.
            # The regular and irregular power series share the same radial ODE.
            # A mode's normalization is fixed across all shell faces.
            low = n[:96] if scaled else n
            b = f(low,u)
            d = f(low,u,True)+b/u
            if len(low)==len(n):
                return b,d
            high = n[96:]
            y = f is spherical_yn
            exponent = -high-1 if y else high
            norm = x if kind=='h' else 2*x
            term = (u/norm)**exponent
            if y:
                term = -term
            elif kind=='h':
                # At x < 5, the regular term in h(2) divided by its irregular
                # normalization is far below double precision for n > 96.
                term = 0.*term
            p = term.copy()
            dp = term*(exponent+1)
            for l in range(1,14):
                term = term*(-u*u)/(2*l*(2*exponent+2*l+1))
                p += term
                dp += term*(exponent+2*l+1)
            return np.hstack((b,p)),np.hstack((d,dp/u))
        if kind=='h':
            j,dj = wave(spherical_jn)
            y,dy = wave(spherical_yn)
            b,d = j-1j*y,dj-1j*dy
        else:
            b,d = wave(spherical_jn if kind=='j' else spherical_yn)
        et = tr*(n*(n+1)*b/u)*sine*s+tt*d*tau
        # Magnetic-type and electric-type coefficients, in that order.
        return np.stack((np.hstack([tt*b*s,et]),np.hstack([b*tau,d*s]),
                         (1j/eta)*np.hstack([-et,tt*b*s]),(1j/eta)*np.hstack([d*s,-b*tau])))
    def medium(radius,eta):
        return np.concatenate([waves(2*x*radius,eta,t) for t in ('j','y')],axis=2)
    # eps_1=4 mu_1=1, eps_2=4/mu mu_2=mu, hence k1=k2=2 k0.
    # Order exterior, outer shell, inner shell. Only tangential E at PEC.
    N = len(angle)
    M = np.zeros((10,N,10*cut),complex)
    B = np.zeros((10,N),complex)
    M[:4,:,:2*cut] = waves(x,1,'h')
    M[:4,:,2*cut:6*cut] = -medium(1,mu/2)
    M[4:8,:,2*cut:6*cut] = medium(.8,mu/2)
    M[4:8,:,6*cut:] = -medium(.8,.5)
    M[8:,:,6*cut:] = medium(.6,.5)[:2]
    B[:4] = -np.array([a,np.ones_like(a),a,-np.ones_like(a)])*np.exp(1j*x*z)
    scale = (np.array([1.]*4+[.8]*4+[.6]*2)[:,None])*np.sqrt(rho*st)
    M = (M*scale[:,:,None]).reshape(-1,10*cut)
    B = (B*scale).ravel()
    norm = np.max(abs(M),axis=0)
    if project:
        # Test against both vector angular harmonics, allowing the sign change
        # of the second component between the E and H combinations.
        T = np.empty((10*cut,10*cut),complex)
        R = np.empty((10*cut,),complex)
        for k in range(0,10,2):
            sign = -1. if k%4 else 1.
            basis1 = np.hstack([s.T,(sign*tau).T])
            basis2 = np.hstack([tau.T,(sign*s).T])
            basis = np.vstack([basis1,basis2])*np.tile(scale[k],2)
            block = slice(k*N,(k+2)*N)
            dst = slice(k*cut,(k+2)*cut)
            T[dst] = basis @ M[block]
            R[dst] = basis @ B[block]
        c = np.linalg.solve(T/norm,R)/norm
    else:
        c = lstsq(M/norm,B,cond=1e-12,lapack_driver='gelsy')[0]/norm
    resid = np.linalg.norm(M@c-B)/np.linalg.norm(B)
    far = (1j)**(n+1)*n*(n+1)*.5
    if scaled:
        from scipy.special import gammaln
        high = n[96:]
        far[96:] *= np.exp(high*np.log(2)+gammaln(high+1)+(high+1)*np.log(x)-gammaln(2*high+1))
    value = A/x*far.dot(c[:cut]-1j*c[cut:2*cut])
    return value,resid


if __name__=='__main__':
    print('x,mu,facets,cutoff,field_re,field_im,residual,vs_mie_dB,vs_mie_pct,vs_last_dB')
    for x,mu in [(2.,2.),(X,MU)]:
        ref = sphere(x,shell(outer_mu=mu))
        for count in (0,28,56):
            last = None
            for cut in ([12,16,20] if count==0 else [16,24,36,48,60,72,84,96]):
                if cut>int((sys.argv[1:] or ['96'])[0]):
                    continue
                z,r = fit(x,mu,cut,count)
                data = (x,mu,count,cut,z.real,z.imag,r,20*np.log10(abs(z/ref)),100*abs(z/ref-1),
                        '' if last is None else 20*np.log10(abs(z/last)))
                print(','.join(map(str,data)),flush=True)
                last = z
