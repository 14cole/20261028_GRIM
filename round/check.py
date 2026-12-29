"""Convergence, calibration and fault sensitivity checks."""
import json
import numpy as np
from cases import SPHERES,EDGES,mie,mfs,A,DB_LIMIT,MAX_REF_RESIDUAL,MAX_REF_CHANGE_DB
from scipy.special import spherical_jn,spherical_yn

def pec(x,nmax=24):
    n=np.arange(1,nmax+1)
    j=spherical_jn(n,x)
    gj=j+x*spherical_jn(n,x,derivative=True)
    h=j-1j*spherical_yn(n,x)
    gh=gj-1j*(spherical_yn(n,x)+x*spherical_yn(n,x,derivative=True))
    return .5j/x * np.sum((-1.)**n*(2*n+1)*(gj/gh-j/h))

def db(field):
    return 20*np.log10(abs(field))

def packet(name,field,**info):
    return dict(name=name,real=field.real,imag=field.imag,**info)

def controls():
    pts=[.02,.01,.005]
    ratios=[float(abs(mie(x,4)/(.5*x*x)-1)) for x in pts]
    assert ratios[-1] < 1e-3
    assert abs(mie(1.7,1,1,.78)-.78*pec(1.7*.78))<1e-12
    print(json.dumps(dict(name='Rayleigh relative errors',ka=pts,errors=ratios)))
    for name,params in SPHERES.items():
        if name=="dip":
            continue  # additional case checked separately in dip.py
        a,b = [mie(*params[:-1],order=i) for i in [16,24]]
        assert abs(a-b)<abs(b)*1e-8
        print(json.dumps(packet(name,b,rel_change=abs(a-b)/abs(b),accepted=True)),flush=True)
    for name in ('loss','mag','high','foam'):
        p=SPHERES[name][:3]
        for n in (10,20,32):
            v,err=mfs('sphere',*p,n=n,quad=64,offset=2.,particular=name=='foam')
            change=db(v/mie(*p))
            print(json.dumps(packet('check-'+name,v,n=n,resid=err,mie_delta_dB=change)),flush=True)
        assert abs(change)<.05

if __name__=='__main__':
    controls()
    for name,p in EDGES.items():
        prev=None
        for n,quad,offset in [(20,56,1.7),(32,72,2.0),(48,88,2.4)]:
            v,res=mfs(name.split('-')[0],*p,n=n,quad=quad,offset=offset,particular='weak' in name)
            change=db(v/prev) if prev is not None else None
            accepted=bool(n==48 and res<MAX_REF_RESIDUAL and abs(change)<=MAX_REF_CHANGE_DB)
            print(json.dumps(packet(name,v,n=n,quad=quad,offset=offset,resid=res,
                                    step_dB=change,accepted=accepted)),flush=True)
            prev=v
