"""Stand-alone convergence and physical checks for mirror.py."""
from pathlib import Path
import csv
from itertools import product
import numpy as np
from scipy.integrate import solve_ivp
from scipy.special import spherical_jn, spherical_yn
from mirror import mirror, coefficients, order, K
root=Path(__file__).resolve().parent
angles=np.arange(91)
materials=[(3.1-.09j,1),(4-.4j,1.2-.3j),(8-.5j,1.5-.8j),(4.,1)]
sizes=[.02,.05,.10,.15,.25,.5,1.,1.5,2.,4.]
def check_rayleigh():
    r=.001
    c=np.cos(2*np.deg2rad(angles))
    for core,e,m in [(r,1,1),(0.,3.1-.09j,1.2-.3j)]:
        electric,magnetic=((1,-.5) if core else ((e-1)/(e+2),(m-1)/(m+2)))
        exact=K*K*r**3*np.array([electric*(1-c)-2*magnetic,-magnetic*(1+c)])
        found=mirror(angles,r,core,e,m)
        errs=abs(found-exact).max(1)/abs(exact).max(1)
        print('Rayleigh errors relative to channel peaks',core,errs)
        assert max(errs)<.001

def ode_coeff(r,core,e,m,n):
    """Outward integration from PEC wall, using x=k0*r as radial coordinate."""
    ell=np.arange(1,n+1)
    def fun(x,y):
        u,du=y.reshape(2,2,n)
        return np.stack([du,(ell*(ell+1)/x**2-e*m)*u]).ravel()
    y0=np.zeros((2,2,n),complex)
    y0[0,0]=y0[1,1]=1
    k=K*r
    ivp=solve_ivp(fun,(K*core,k),y0.ravel(),rtol=2e-12,atol=1e-14,method='DOP853')
    assert ivp.success
    u,v=ivp.y[:,-1].reshape(2,2,n)
    v=v/np.array([e,m])[:,None]
    def wronskian(fn):
        j=fn(ell,k);dj=fn(ell,k,True)
        return (j+k*dj)*u-k*j*v
    a=wronskian(spherical_jn)
    return a/(a-1j*wronskian(spherical_yn))
def ode_control():
    errors=[]
    for r,q,(e,m) in product([.05,.25,1,4],[.5,.9],materials):
        a=np.asarray(coefficients(r,q*r,e,m))
        b=ode_coeff(r,q*r,e,m,len(a[0]))
        errors.append(abs(a-b).max())
    print('ODE control over',len(errors),'coatings. Max absolute partial-wave error',max(errors))
    assert max(errors)<1e-8
def series():
    rows=[];unitarity=[];absorption=[];sym=[]
    for r in sizes:
        for q,e,m in [(1,1,1)]+[(f,a,b) for f,(a,b) in product([0,.5,.9],materials)]:
            z=mirror(angles,r,r*q,e,m)
            y=mirror(angles,r,r*q,e,m,order(r)+14)
            assert np.all(np.isfinite(z)) and np.all(np.isfinite(y))
            sym.append(abs(z[0,0]-z[1,0])/abs(z).max())
            assert z[1,-1]==0
            ab=np.asarray(coefficients(r,r*q,e,m))
            dissipated=ab.real-abs(ab)**2
            if not (np.imag(e) or np.imag(m)):
                unitarity.append(abs(dissipated).max())
            else:absorption.append(dissipated.min())
            for i,p in enumerate(['VV','HH']):
                mask=abs(y[i])>0
                ratio=z[i,mask]/y[i,mask]
                db=abs(20*np.log10(abs(ratio)))
                rows.append(dict(radius=r,core_ratio=q,eps=e,mu=m,pol=p,n=order(r),points=mask.sum(),
                    max_db=db.max(),max_local=max(abs(ratio-1)),max_peak=max(abs(y[i]-z[i]))/max(abs(y[i]))))
    with (root/'mirror_convergence.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
    print(len(rows)//2,'cases,',sum(a['points'] for a in rows),'nonzero samples')
    print('N vs N+14 max',*(f"{key}={max(a[key] for a in rows):.5g}" for key in ['max_db','max_local','max_peak']))
    print('Max lossless unitarity error',max(unitarity),'minimum absorption',min(absorption),'normal symmetry',max(sym))
    assert max(unitarity)<1e-10 and min(absorption)>-1e-11 and max(sym)<1e-11
    assert max(a['max_db'] for a in rows)<.01 and max(a['max_local'] for a in rows)<.001
def limits():
    diff=[];thin=[]
    for r in sizes:
        pec=mirror(angles,r*.5,r*.5)
        air=mirror(angles,r,r*.5,1,1)
        diff.append(abs(pec-air).max()/abs(pec).max())
        pec=mirror(angles,r,r)
        coat=mirror(angles,r,r*(1-1e-8),4-.4j,1.2-.3j)
        thin.append(abs(coat-pec).max()/abs(pec).max())
    print('Max relative peak change with air shell',max(diff),'and shell of 1e-8 radius thickness',max(thin))
    assert max(diff)<1e-10 and max(thin)<1e-5
def fault():
    ref=mirror(angles,.15,.075,3.1-.09j)[1]
    i=np.flatnonzero((abs(ref)>.002*abs(ref).max())&(abs(ref)<.01*abs(ref).max()))[0]
    faulty=ref[i]+.01*abs(ref).max()*ref[i]/abs(ref[i])
    db=20*np.log10(abs(faulty/ref[i]))
    print('1% peak fault, HH at',angles[i],'deg. Change',db,'dB')
    assert db>3
if __name__=='__main__':
    check_rayleigh();limits();series();fault();ode_control()
