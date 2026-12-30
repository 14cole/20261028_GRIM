"""Radial equations for an ideal concentric layered PEC sphere. Time exp(+iwt)."""
from geometry import *
from scipy.special import spherical_jn,spherical_yn
from scipy.integrate import solve_ivp
import csv

def riccati(n,z):
    def pair(f):
        a=f(n,z)
        return z*a,a+z*f(n,z,derivative=True)
    return *pair(spherical_jn),*pair(spherical_yn)

def admittance(n,k,core,stack,use_ode):
    # Entries across each interface are u, u'/mu (TE) and v, v'/eps (TM).
    # Prime is differentiation with respect to vacuum k*r.
    x=k*core
    state=np.repeat([0j,1.,1.,0.],len(n)).reshape(4,-1)
    for radius,(e,m) in stack:
        y=k*radius
        if use_ode:
            def rhs(t,v):
                a,b,c,d=v.reshape(4,-1)
                w=n*(n+1)/t**2-e*m
                return np.r_[m*b,w*a/m,e*d,w*c/e]
            sol=solve_ivp(rhs,[x,y],state.ravel(),method='DOP853',rtol=2.e-12,atol=2.e-14)
            assert sol.success
            state=sol.y[:,-1].reshape(4,-1)
        else:
            q=np.sqrt(e*m)
            a,b,c,d=riccati(n,q*x)
            h,i,j,l=riccati(n,q*y)
            for off,scale in [(0,m),(2,e)]:
                v,dv=state[off:off+2]
                g=dv*scale/q
                # The determinant of the regular and singular basis is unity.
                left,right=v*d-g*c,g*a-v*b
                state[off]=h*left+j*right
                state[off+1]=(i*left+l*right)*q/scale
        x=y
    a,b,c,d=state
    return 1j*a/b,-1j*d/c

def scatter(n,k,r,te,tm):
    p,p1,y,y1=riccati(n,k*r)
    h,h1=p-1j*y,p1-1j*y1
    u=(p1-1j*tm*p)/(h1-1j*tm*h)
    v=(p+1j*te*p1)/(h+1j*te*h1)
    return 1j*np.sum((-1.)**n*(2*n+1)*(u-v))/(2*k)

def reference(stack,f):
    k=2*np.pi*f/C
    n=np.arange(1,37)
    x=stack[-1][0]
    def field(N,ode):
        return scatter(N,k,x,*admittance(N,k,CORE,stack,ode))
    v=field(n,True)
    w=field(n,False)
    short=field(n[:24],True)
    air=[(r,AIR) for r,p in stack]
    blank=scatter(n,k,x,*admittance(n,k,CORE,air,True))
    bare=scatter(n,k,CORE,0.,0.)
    te,tm=admittance(np.array([0]),k,CORE,stack,True)
    # With the radial curvature term zero this is the planar normal-incidence slab.
    assert abs(te-tm).max()<1.e-10
    scalar=scatter(n,k,x,te,tm)
    spread=np.ptp(db(np.array([v,w,short])))
    assert spread<1e-6 and abs(db(blank)-db(bare))<1e-6
    return dict(GHz=f,real=v.real,imag=v.imag,series_dBsm=db(v),series_check_dB=spread,
                complex_check_m=abs(v-w),air_check_dB=abs(db(blank)-db(bare)),
                norm_Z_re=te[0].real,norm_Z_im=te[0].imag,scalar_dBsm=db(scalar))

if __name__=='__main__':
    rows=[dict(name=name,**reference(stack,f)) for name,stack in STACKS.items() for f in FS]
    with (HERE/'series.csv').open('w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
