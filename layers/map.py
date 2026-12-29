"""Ideal model isolation using cylindrical partial waves, +iwt, units mm, GHz."""
import numpy as np, scipy.special as sp, csv,itertools,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]/'grim/tools/GHOST'
F=root/'ghost_backend/geometry/geometries/coating_examples'
eta=376.730313668
k=lambda f:2*np.pi*f/299.792458
def modes(kind,f,r,d,e,m,pol,z=None,extra=22,wrong=False):
    # r is midsurface for a free layer, outer surface for backed.
    a,b=(e,m) if pol=='HH' else (m,e)
    K=k(f); g=np.sqrt(e*m+0j); x=K*r;h=K*d
    free=kind in ['shell','thin']
    n=np.arange(int(np.ceil(x))+extra)
    def trace(x,g=1,b=1):
        return sp.jv(n,x*g),sp.jvp(n,x*g)*g/b
    j,jp=trace(x)
    if kind=='thin':
        t=(n/x)**2
        p,q=np.clip([np.real(1-1/b),np.real(1-b)],0.,1.)
        A=h*(a-1+(1 if not wrong else -1)*(1-1/b)*t/(1+p*h*h*t/12))
        B=h*(b-1)/(1+q*h*h*t/12)
        u,v=(1-A*B/4)*j+B*jp,(1-A*B/4)*jp-A*j
    elif kind=='ibc':
        Z=1j*m/g*np.tan(g*h) if z is None else z/eta
        u,v=(Z,1j) if pol=='HH' else (1,1j*Z)
    else:
        inner=x-h*(.5 if free else 1)
        u0,v0=trace(inner) if free else ((0,1) if pol=='HH' else (1,0))
        j0,d0=trace(inner,g,b)
        c=u0*sp.h2vp(n,inner*g)*g/b-v0*sp.hankel2(n,inner*g)
        s=v0*j0-u0*d0
        if free:
            x+=h/2
            j,jp=trace(x)
        u=c*sp.jv(n,x*g)+s*sp.hankel2(n,x*g)
        v=(c*sp.jvp(n,x*g)+s*sp.h2vp(n,x*g))*g/b
    C=(v*j-u*jp)/(sp.h2vp(n,x)*u-sp.hankel2(n,x)*v)
    return 4j*np.dot(np.where(n==0,1,2)*(-1.)**n,C)
db=lambda z:20*np.log10(abs(z))
def cases():
    for f,r,d,(e,m) in itertools.product([1,3,6,10,18],[5,15,51.562,100],[.1,.25,.5,.762,1,2],
                [(2.5,1),(4-.1j,1),(5.8,1),(6-1.5j,1.6-.45j),(10-5j,1)]):
        yield f,r,d,e,m,None
    for f,R,X in np.loadtxt(F/'example_coating_30mil.csv',skiprows=1,delimiter=','):
        yield f*1e-9,51.562,.762,4-.1j,1,R+1j*X
def run():
    rows=[]
    for f,r,d,e,m,z in cases():
        tau=k(f)*d*abs(np.sqrt(e*m))
        for pol in ['HH','VV']:
            for kind,solid in [('ibc','backed'),('thin','shell')]:
                if kind=='thin' and (tau>.15 or d/r>.05 or z is not None):continue
                args=(f,r,d,e,m,pol)
                model=modes(kind,*args,z=z)
                full=modes(solid,*args)
                c=max(abs(db(modes(solid,*args,extra=32)/full)),abs(db(modes(kind,*args,z=z,extra=32)/model)))
                rows.append(dict(kind=kind,pol=pol,file=z is not None,f=f,r=r,d=d,e=e,m=m,tau=tau,ratio=d/r,
                     model=abs(model),solid=abs(full),dB=db(model/full),pct=100*abs(model/full-1),convergence=c))
    assert all(np.isfinite(v['dB']) and v['convergence']<.01 for v in rows)
    with open('grid.csv','w') as out:
        w=csv.DictWriter(out,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    for kind in ['ibc','thin','file']:
        g=[v for v in rows if ('file' if v['file'] else v['kind'])==kind]
        for h,t in [(1,10),(.05,.15),(.05,.3),(.05,.6),(.10,.3),(.25,.3),(.05,1.2),(.02,.15)]:
            a=[v for v in g if v['ratio']<=h and v['tau']<=t]
            if not a: continue
            print(kind,h,t,len(a),sum(abs(v['dB'])>3 for v in a),max(abs(v['dB']) for v in a))
        print('worst',max(g,key=lambda v:abs(v['dB'])))
def fresnel(e,m,h,theta,pol):
    c=np.cos(np.radians(theta));g=np.sqrt(e*m-1+c*c+0j)
    y=g/(m if pol=='HH' else e);R=(c-y)/(c+y);p=np.exp(-2j*h*g)
    return R*(1-p)/(1-R*R*p)*np.exp(1j*h*c)
def check():
    from ghost_backend.twod.formulations.thin_layer_qualification import planar_scattering
    # Bessel calibration with air cladding
    for pol in ['HH','VV']:
        for f in (1,10,18):
            err=modes('backed',f,10,1,1,1,pol)/modes('ibc',f,9,0,1,1,pol)-1
            print('air coating',pol,f,abs(err));assert abs(err)<1e-10
    sheet=np.loadtxt(F/'example_coating_30mil.csv',skiprows=1,delimiter=',')
    g=np.sqrt(4-.1j)
    Z=1j*eta/g*np.tan(g*k(sheet[:,0]*1.e-9)*.762)
    print('csv max absolute ohms',max(abs(Z-sheet[:,1]-1j*sheet[:,2])))
    for h in [.05,.025,.0125,.00625]:
        e=4;th=np.array([0.,15.,30.,45.,60.,75.])
        r=fresnel(e,1,h,th,'VV')
        sheet,exact=planar_scattering(e,1,h,1,'TE',th)
        assert np.max(abs(exact[:,0]-r))<1.e-12
        # Solve the documented sign and the implemented one by a transfer matrix.
        def jump(sign):
            a=np.sin(np.deg2rad(th))**2
            c=np.sqrt(1-a)
            F=sign*h*(1-1/e)*a/(1+(1-1/e)*h*h*a/12)
            B=h*(e-1)
            D=1-F*B/4
            return (F-c*c*B)/(2j*c*D-F-c*c*B)
        print('k0d',h,'exact',abs(r),'doc dB',db(jump(-1)/r),'impl dB',db(sheet[:,0]/r),
              'peak level',db(r/max(abs(r))),'doc pct',100*abs(jump(-1)-r)/max(abs(r)))
        assert max(abs(jump(1)-sheet[:,0]))<1.e-12
        assert abs(db(jump(-1)[-1]/r[-1]))>3
if __name__=='__main__':run();check()
