"""External reference. No import of GRIM or GHOST. Units m, GHz, exp(+i omega t)."""
import numpy as np
import mpmath as mp

X,Y=.317,.193
A=np.array([0.,27.,90.])
E=np.array([1.,5.,15.,30.,45.,60.,75.,90.])
F=np.arange(1.,11.)
ETA=376.730313668
# Outer to inner, relative permittivity and permeability, thickness m on PEC.
STACKS={
    'thin': [(4.-.3j,1.+0j,.00254)],
    'double': [(2.1-.03j,1.+0j,.004),(4.-.8j,1.4-.25j,.005)],
    'twin_a': [(1.25-.25j,1.25-.25j,.008)],
    'twin_b': [(2.5-.5j,2.5-.5j,.004)]}

def plane(layers,f,e,pol,dps):
    """Enforce tangential continuity of the forward and backward traveling waves."""
    with mp.workdps(dps):
        u=mp.sin(mp.radians(e))
        k=2*mp.pi*f*10**9/299792458
        z0=u if pol=='VV' else 1/u
        n=2*len(layers)+1
        m=mp.matrix(n)
        b=mp.matrix(n,1)
        # Unknown 0 is reflected tangential E, at the illuminated outer boundary.
        m[0,0], m[1,0] = 1,-1/z0
        b[0],b[1]=-1,-1/z0
        for i,(eps,mu,d) in enumerate(layers):
            eps,mu=mp.mpc(eps),mp.mpc(mu)
            w=mp.sqrt(eps*mu-(1-u*u))
            z=w/eps if pol=='VV' else mu/w
            for j,s in enumerate((1,-1)):
                a=2*i; col=1+a+j
                m[a,col]=-1
                m[a+1,col]=-s/z
                p=mp.exp(-1j*s*k*w*d)
                m[a+2,col]=p
                if a+3<n: m[a+3,col]=s*p/z
        r=mp.lu_solve(m,b)[0]
        assert abs(r)<=1+mp.mpf('1e-20')
        return -r  # relative to metal

def scalar(layers,f):
    # Infer normal z from directly solved reflection. Both polarizations agree at normal.
    with mp.workdps(60):
        r=plane(layers,f,90,'VV',60)
        return complex((1-r)/(1+r))

def aperture(f,a,e):
    """Centered rectangle. Twice the incident phase slope, f in GHz."""
    k=2*np.pi*f/.299792458
    x,y=np.radians([a,e])
    return (-1j*k/(2*np.pi)*X*Y*np.sin(y)
            *np.sinc(k*X*np.cos(x)*np.cos(y)/np.pi)
            *np.sinc(k*Y*np.sin(x)*np.cos(y)/np.pi))

def ref(layers):
    shape=(len(A),len(E),len(F),2)
    exact=np.empty(shape,complex); local=np.empty_like(exact)
    residual=0.
    for h,f in enumerate(F):
        z=scalar(layers,float(f))
        for j,e in enumerate(E):
            u=np.sin(np.radians(e))
            for l,p in enumerate(['VV','HH']):
                r=plane(layers,float(f),float(e),p,70)
                v=plane(layers,float(f),float(e),p,35)
                with mp.workdps(80): residual=max(residual,float(abs(r-v)))
                r0=(u-z)/(u+z) if p=='VV' else (1-z*u)/(1+z*u)
                for i,a in enumerate(A):
                    g=aperture(f,a,e)
                    exact[i,j,h,l]=g*complex(r)
                    local[i,j,h,l]=g*r0
    return exact,local,residual

def db(x): return 10*np.log10(4*np.pi*abs(x)**2+1e-100)

if __name__=='__main__':
    refs={}
    for name,stack in STACKS.items():
        r,b,u=ref(stack)
        refs[name]=r
        print(name, u)
        d=db(b)-db(r)
        for p in [0,1]:
            j,h=np.unravel_index(abs(d[0,:,:,p]).argmax(),d[0,:,:,p].shape)
            print('count >3',np.sum(abs(d[0,:,:,p])>3),'worst e,f,p',E[j],F[h],p,d[0,j,h,p],db(r)[0,j,h,p])
    u=db(refs['twin_a'])-db(refs['twin_b'])
    j,h,p=np.unravel_index(abs(u[0]).argmax(),u[0].shape)
    print('twin e,f,p',E[j],F[h],p,u[0,j,h,p])
