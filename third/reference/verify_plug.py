"""Independent controls on the grounded slab derivative and guided propagation."""
from pathlib import Path
import numpy as np
from scipy.special import roots_legendre,j1
from scipy.integrate import solve_ivp
from mirror import mirror
from plug import plug,_origin,_integral,tm_mode,tm_dispersion,tm_thickness,K
root=Path(__file__).resolve().parent
theta=np.arange(0.,90.)
# Normal incidence and many oblique angles. Exclude exact tangent.
materials=[(3-.03j,1,.02),(8-.05j,1,.086871968695),(4,1,.05),(4-.4j,1.2-.3j,.07)]

def halfsphere():
    # A stack of infinitesimally thin circular perturbations in vacuum over
    # PEC occupies a hemisphere. Integrate their derivatives and compare to
    # the exact image result differentiated at zero material contrast.
    errors=[]
    for r in [.001,.03,.18,.55]:
        for de,dm in [(1,0),(0,1),(1-.1j,.7-.2j)]:
            x,w=roots_legendre(48)
            z=(x+1)*r/2
            rr=np.sqrt(r*r-z*z)
            arg=2*K*np.sin(np.deg2rad(theta))[:,None]*rr
            area=np.pi*rr**2*np.divide(2*j1(arg),arg,out=np.ones_like(arg),where=arg!=0)
            E,H=_origin(theta,r,1,1,z-r)
            ref=K*K/(4*np.pi)*((de*E+dm*H)*area)@(w*r/2)
            # Translation by -r in z moves the mirror plane to the bottom of the slice stack.
            shift=np.exp(-2j*K*r*np.cos(np.deg2rad(theta)))
            def diff(h):
                def value(ds):return mirror(theta,r,0,1+ds*de,1+ds*dm)
                return (value(h)-value(-h))/(2*h)
            exact=shift*(4*diff(.00025)-diff(.0005))/3
            errors.append(np.max(abs(exact-ref))/np.max(abs(exact)))
    print('Hemisphere slices vs Mie derivative, max relative to joint peak',max(errors),flush=True)
    assert max(errors)<1e-6

def fresnel(angles,height,e,m):
    # Independent Airy reflection by summing the down/up waves. PEC load −1.
    c=np.cos(np.deg2rad(angles));s=np.sin(np.deg2rad(angles))
    q=np.sqrt(complex(e*m)-s*s)
    z=np.stack([q/e,m/q])
    z0=np.stack([c,1/c])
    reflection=(z-z0)/(z+z0)
    turn=np.exp(-2j*K*q*height)
    return (reflection-turn)/(1-reflection*turn)

def uniform():
    errors=[]
    for e,m,h in materials:
        for de,dm in [(1,0),(0,1),(.3-.1j,.2-.1j)]:
            def diff(a):
                def val(ds):return fresnel(theta,h,e+de*ds,m+dm*ds)
                return (val(a)-val(-a))/(2*a)
            spec=(4*diff(.00005)-diff(.0001))/3
            dz=_integral(theta,h,e,m,de,dm,0,-h,32,cross=True)
            derivative=-1j*K*dz/(2*np.cos(np.deg2rad(theta)))
            errors.append(np.max(abs(derivative-spec))/np.max(abs(spec)))
    print('Specular bilinear form vs independent Fresnel derivative, max relative to peak',max(errors),flush=True)
    assert max(errors)<1e-6

def guided():
    errors=[]
    for e in [3-.03j,8-.05j]:
        h=tm_thickness(1.5,e.real)
        for ep in [e.real,e]:
            n=tm_mode(h,ep)
            def f(y,z):return [z[1],(n*n-ep)*K*K*z[0]]
            # Integrate the lateral magnetic field from its PEC Neumann wall.
            u,v=solve_ivp(f,(-h,0),[1+0j,0j],rtol=1.e-12,atol=1.e-14,method='DOP853').y[:,-1]
            expected=-np.sqrt(n*n-1)*K*u
            residual=abs((v/ep-expected)/expected)
            errors.append(residual)
            phase=np.exp(-2j*K*n/3)
            print('TM',ep,'height',h,'index',n,'phase increment, degrees',np.angle(phase,deg=True),'magnitude',abs(phase),'ODE residual',residual,flush=True)
    assert max(errors)<1e-7

def plug_convergence():
    dbs=[];loc=[];lat=[]
    for e,m,h in materials:
        for de,dm in [(.003,0),(.0015,0),(0,.003),(.003,.003)]:
            r=.12
            a=plug(theta,r,h,e,m,de,dm,n=32)
            b=plug(theta,r,h,e,m,de,dm,n=64)
            dbs.append(np.max(abs(20*np.log10(abs(a/b)))))
            loc.append(np.max(abs(a/b-1)))
            # Direct disk integration in polar coordinates, elementary azimuthal quadrature.
            nodes,w=roots_legendre(30)
            rho=(nodes+1)*r/2
            phi=np.arange(40)*K/40
            avg=np.exp(2j*K*np.sin(np.deg2rad(theta))[:,None,None]*rho[None,:,None]*np.cos(phi)).mean(2)
            disk=K*(avg@(rho*w*r/2))
            direct=K*K/(4*np.pi)*disk*_integral(theta,h,e,m,de,dm,0,-h,50)
            lat.append(np.max(abs(direct/b-1)))
    print('32 vs 64 nodes. Max dB',max(dbs),'max relative complex',max(loc),'disk integral check',max(lat),flush=True)
    assert max(dbs)<.01 and max(loc)<.001 and max(lat)<1e-7
if __name__=='__main__':
    guided();uniform();plug_convergence();halfsphere()
