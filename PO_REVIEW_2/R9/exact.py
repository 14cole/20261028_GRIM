"""Independent concentric PEC core and homogeneous shell reference, exp(+iwt)."""
import csv
import numpy as np
from scipy.special import spherical_jn, spherical_yn
from scipy.integrate import solve_ivp

from spheres import ROOT, HERE, FREQ, COATS, RADII, EX

ETA = 376.730313668
D = 0.00254


def material(name,f):
    variant={'dielectric':'lossy_dielectric','magnetic':'magnetic_loss'}[name]
    a=np.loadtxt(ROOT/f'tools/FREDDY/materials/demo_{variant}.csv',delimiter=',',skiprows=1)
    b=np.loadtxt(EX/f'{name}_100mil.csv',delimiter=',',skiprows=1)
    eps,mu=[np.interp(f*1e9,a[:,0],a[:,j]+1j*a[:,j+1]) for j in (1,3)]
    g,=b[b[:,0]==f*1e9]
    z=(g[1]+1j*g[2])/ETA
    plane=1j*np.sqrt(mu/eps)*np.tan(2*np.pi*f/.299792458*np.sqrt(eps*mu)*D)
    assert abs(plane-z)*ETA < 3e-7
    return eps,mu,z,abs(plane-z)*ETA


def regular(n,x):
    def pair(func):
        t=func(n,x)
        return x*t,t+x*func(n,x,True)
    return *pair(spherical_jn),*pair(spherical_yn)


def shell(n,x0,x,eps,mu):
    m=np.sqrt(eps*mu)
    p,d,y,w=regular(n,m*x)
    a,b,c,h=regular(n,m*x0)
    eta=mu/m
    return 1j*eta*(p*c-y*a)/(d*c-w*a),-1j*eta*(d*h-w*b)/(p*h-y*b)


def radial(n,x0,x,eps,mu):
    """Independent outward propagation of the radial Cauchy data."""
    def rhs(s,y):
        a,b,c,d=y.reshape(4,-1)
        g=n*(n+1)/s**2-eps*mu
        return np.r_[b,g*a,d,g*c]
    y0=np.repeat([0j,1.,1.,0.],len(n))
    sol=solve_ivp(rhs,[x0,x],y0,method='DOP853',rtol=2e-12,atol=1e-14)
    assert sol.success
    a,b,c,d=sol.y[:,-1].reshape(4,-1)
    return 1j*mu*a/b,-1j*d/(eps*c)


def field(n,k,x,te,tm):
    p,d,y,w=regular(n,x)
    h=p-1j*y
    g=d-1j*w
    a=(d-1j*tm*p)/(g-1j*tm*h)
    b=(p+1j*te*d)/(h+1j*te*g)
    return 1j*np.sum((-1.)**n*(2*n+1)*(a-b))/(2*k)


def scalar_check(k,x,z):
    """Independent scalar series via cylindrical half-integer Bessel functions."""
    import mpmath as mp
    with mp.workdps(40):
        x=mp.mpf(float(x))
        z=mp.mpc(complex(z))
        a=mp.besselj(mp.mpf('.5'),x)
        b=mp.bessely(mp.mpf('.5'),x)
        total=mp.mpc(0)
        for n in range(1,45):
            j=mp.besselj(n+mp.mpf('.5'),x)
            y=mp.bessely(n+mp.mpf('.5'),x)
            dj=a-n*j/x
            dy=b-n*y/x
            t=(dj-1j*z*j)/(dj-1j*z*j-1j*(dy-1j*z*y))
            u=(j+1j*z*dj)/(j+1j*z*dj-1j*(y+1j*z*dy))
            total+=(-1)**n*(2*n+1)*(t-u)
            a,b=j,y
        return complex(1j*total/(2*k))


def level(z):
    return 10*np.log10(4*np.pi*abs(z)**2)


def controls(mm,f,name):
    e,m,z,err=material(name,f)
    k=2*np.pi*f/.299792458
    x=k*mm*.001
    xi=x-k*D
    assert xi>0
    n=np.arange(1,37)
    def calc(n,propagate):
        return field(n,k,x,*propagate(n,xi,x,e,m))
    exact=calc(n,shell)
    direct=calc(n,radial)
    short=calc(n[:28],shell)
    ibc=field(n,k,x,z,z)
    scalar_err=abs(level(ibc)-level(scalar_check(k,x,z)))
    assert scalar_err < 1e-9
    conductor=field(n,k,xi,0,0)
    air=field(n,k,x,*shell(n,xi,x,1.,1.))
    check=max(abs(level(exact)-level(a)) for a in [direct,short])
    air_err=abs(level(air)-level(conductor))
    assert check<1.e-6 and air_err<1.e-8
    return dict(material=name,mm=mm,GHz=f,eps_re=e.real,eps_im=e.imag,mu_re=m.real,mu_im=m.imag,
                export_error_ohm=err,ibc=level(ibc),layer=level(exact),
                ibc_minus_layer=level(ibc)-level(exact),numerical_check_dB=check,
                air_check_dB=air_err,ibc_check_dB=scalar_err,complex_check_m=abs(exact-direct))


def generate():
    records=[controls(r,f,c) for r in RADII for c in COATS for f in FREQ]
    with (HERE/'reference.csv').open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(records[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(records)
    return records


if __name__=='__main__':
    generate()
