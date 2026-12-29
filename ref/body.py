"""2-D cylinder broadside Ez/Hz and sphere monostatic partial waves. e^+jwt."""
from .fields import *
import scipy.special as sp

def back(shape,x,d,e,m,z=None,extra=0):
    # x=k0 outer radius, d=k0 thickness. z=Zs/eta0 or None for exact PEC shell.
    sphere=shape=='sphere'
    n=np.arange(int(sphere),int(x+5*x**(1/3)+14+extra))
    def pair(u):
        if sphere:
            j,y=sp.spherical_jn,sp.spherical_yn
            return j(n,u)*u,y(n,u)*u,j(n,u)+u*j(n,u,True),y(n,u)+u*y(n,u,True)
        return sp.jv(n,u),sp.yv(n,u),sp.jvp(n,u),sp.yvp(n,u)
    J,Y,P,Q=pair(x)
    def coeff(E):
        if z is None:
            h=np.sqrt(complex(e*m))
            a,b,l,r=pair(h*(x-d))
            A,B,C,D=pair(h*x)
            U,V=(b,-a) if E else (r,-l)
            F,G=A*U+B*V,(C*U+D*V)*h/(m if E else e)
        else:
            F,G=(-1j*z,1) if E else (1,1j*z)
        return -(J*G-P*F)/((J-1j*Y)*G-(P-1j*Q)*F)
    if sphere:return np.sum((-1.)**n*(2*n+1)*(coeff(True)-coeff(False)))
    return np.sum((-1.)**n*(2-(n==0))*coeff(shape=='Ez'))

def shells():
    for e,m,d in [(4-.2j,1,.12),(4-.2j,1,.78),(2.5-.4j,1.2-.1j,.5),(1,1,.78)]:
        L=[(d/k/10,e,m)]
        b=results(L)[2]
        z=(1+b)/(1-b)
        assert abs(z-1j*np.sqrt(m/e)*np.tan(d*np.sqrt(e*m)))<1e-11
        for x in [1.,3.,10.,40.]:
            for shape in ['Ez','Hz','sphere']:
                truth=back(shape,x,d,e,m)
                model=back(shape,x,d,e,m,z)
                assert abs(back(shape,x,d,e,m,extra=12)-truth)<1e-7
                if e==1:
                    assert abs(truth-back(shape,x-d,0,1,1,0))<1e-8
                yield shape,x,d,e,m,z,truth,model
def spectra():
    for label,d,e,m,f0,f1 in [('loss',.003,4-.35j,1,1,25),('null',.005,4,1,2,13),
       ('alias',32*np.pi/k/2,4,1,1,2),('flat',.000001,1,1,1,2),('sharp',.015,9-.0002j,1,1,20)]:
        f=np.linspace(f0,f1,100001)
        z=1j*eta*np.sqrt(m/e)*np.tan(k*f*d*np.sqrt(e*m))
        yield label,d,e,m,f,(z-eta)/(z+eta)
