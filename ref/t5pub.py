"""Published T5 calculations. Run from review root via refenv."""
from pathlib import Path
import numpy as np,json
from scipy.special import roots_legendre
c=299792458
eta=376.730313412
e0=1/(eta*c)
def gauss(a,b,n):
    x,w=roots_legendre(n)
    return a+(x+1)*(b-a)/2,w*(b-a)/2
def published(n):
    th,w=gauss(0,np.pi/2,n)
    lam,v=gauss(c/15e9,c/7e9,4*n)
    a=np.cos(th[:,None])
    data=dict(angle=np.rad2deg(th),f=c/lam*1e-9,w=w*np.cos(th),v=v)
    designs=[[(2.807,.996)],[(3.7627,0),(5.7119,5.2881)]]
    for idx,layers in enumerate(designs):
        ecols=[]
        for e,sig in layers:ecols.append(e-1j*sig*eta*lam/(2*np.pi))
        data['materials'+str(idx)]=np.array(ecols)
        for pol in ('te','tm'):
            E,H=0,1
            for e in reversed(ecols):
                k=np.sqrt(e-1+a*a)
                z=1/k if pol=='te' else k/e
                arg=2*np.pi*k*.005/len(layers)/lam
                E,H=E*np.cos(arg)+1j*z*H*np.sin(arg),H*np.cos(arg)+1j*E/z*np.sin(arg)
            q=1/a if pol=='te' else a
            r=(E-q*H)/(E+q*H)
            data[pol+str(idx)]=r
            if pol=='te':
                score=data['w']@(-np.log(abs(r)))@v/(2*np.pi**2*.005*np.pi/4)
                print(n,idx,score)
    return data
def bound(n):
    # Causal matched electric & magnetic Debye stacks give no internal
    # reflections. Integral over wavelength has a closed-form primitive.
    f=np.geomspace(.00001,100000,n)
    lam=c/(f*1e9)
    result=dict(f=f)
    for name,layers in [('mag',[(.002,6.,2.2)]),('mag2',[(.001,16.,.85),(.004,3.,8.)])]:
        m=np.array([1+x/(1+1j*f/fc) for d,x,fc in layers])
        t=np.array([d for d,x,fc in layers])
        r=-np.exp(-4j*np.pi*(t@m)/lam)
        limit=2*np.pi**2*sum(d*(1+x) for d,x,fc in layers)
        exact=4*np.pi*sum(d*x*(np.arctan(lam[0]*fc*1e9/c)-np.arctan(lam[-1]*fc*1e9/c)) for d,x,fc in layers)
        calc=np.trapezoid(np.log(abs(r)),lam)
        print(n,name,calc/limit,exact/limit)
        assert abs((exact-calc)/limit)<2e-6
        result.update({name:r,name+'d':t,name+'mat':m,name+'limit':limit,name+'exact':exact})
    return result
def screens():
    f=np.linspace(1,19,1801)
    u=-1j/np.tan(np.pi*f/20)
    R=377.
    # At the incident sheet Y=g+u. Two identical quarter-wave
    # spacers give a rational second-order admittance. Choose y(0)=1
    # and y'(0)=0 at u=0 for maximally flat matching.
    yS=eta/R+u
    h=np.sqrt(2.)
    yJ=1-1/h+(1+h*u+u*u)/(h+2*u)
    return dict(f=f,S=(1-yS)/(1+yS),J=(1-yJ)/(1+yJ),Rs=[R,eta/(1-1/h),eta/h],d=c/4e10)
if __name__=='__main__':
    published(48)
    bound(16385)
    for name,results in [('plates',published(112)),('screens',screens()),('bound',bound(32769))]:
        np.savez_compressed(Path('cases/t5pub_'+name+'.npz'),**results)
