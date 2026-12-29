"""Independent reference checks. No GHOST imports."""
from independent import *

def direct_map(half,hard,N,M):
    n=np.arange(-M,M+1)
    d=outgoing(abs(n),R*K)/R
    T=basis(np.arange(int(not hard),N+1),n*2*half,hard)
    w=half/np.pi*(1/d if hard else d)
    return (T*w)@T.conj().T

def direct_radial(nu,eps,hard):
    k=K*np.sqrt(eps+0j)
    x,y=k*R,k*B
    a=(sp.yvp if hard else sp.yv)(nu,y)
    b=(sp.jvp if hard else sp.jv)(nu,y)
    return x*(sp.jvp(nu,x)*a-sp.yvp(nu,x)*b)/(sp.jv(nu,x)*a-sp.yv(nu,x)*b)

def controls():
    ratios=[]
    errors=[]
    slopes=[]
    n=np.arange(64,99)
    z=K*R
    target=z*sp.h2vp(n,z)/sp.hankel2(n,z)
    print('outer derivative relative',max(abs(outgoing(n,z)/target-1)))
    for hard in (False,True):
        for half in (HALF,INTEGER):
            fast=maps(half,24,4000)[int(hard)]
            direct=direct_map(half,hard,24,4000)
            sl=slice(int(not hard),None)
            errors.append(np.max(abs(direct-fast[sl,sl]))/np.max(abs(direct)))
        for eps in (1.,EPS):
            for nu in ([0] if hard else [])+[20.,40.,np.pi/(2*HALF),100.,120.]:
                ratios.append(abs(radial(nu,eps,hard)/direct_radial(nu,eps,hard)-1))
    print('max projected exterior operator relative error',max(errors))
    print('max radial slope relative error',max(ratios))
    assert max(errors)<1.e-9 and max(ratios)<1.e-9
    for pol in ['HH','VV']:
        a=solve_case(HALF,EPS,pol,N=96,M=90000)
        e=solve_case(HALF,EPS,pol,N=96,M=90000,fault=True)
        rel=100*np.max(abs(a-e))/np.max(abs(a))
        print(pol,'1% admittance fault, peak %',rel)
        assert rel>.1
        target=shape(HALF,pol)
        for N,depth in [(24,1.e-5),(48,1.e-6),(96,1.e-7)]:
            a=solve_case(HALF,1.,pol,N,M=90000,b=R-depth,pool=96)
            print(pol,'depth',depth,'N',N,'relative to first variation, peak %',
                  100*np.max(abs(a/depth-target))/np.max(abs(target)))

if __name__=='__main__':
    controls()
