"""Independent cylindrical transmission benchmark for the two-layer circle in sample.py."""
import numpy as np
from scipy.special import jv,yv,jvp,yvp,hankel2,h2vp

def backscatter(core,frequency,limit):
    k0=2*np.pi*frequency*1e9/299792458
    e1,e2=3.4-.08j,float(core)
    k1,k2=k0*np.sqrt(e1),k0*np.sqrt(e2)
    a,b=.045,.10
    result=[]
    for p,q in [(e1,e2),(1,1)]:
        total=0j
        for n in range(limit+1):
            def trace(k,u,x,F,D):
                return np.array([F(n,k*x),k*D(n,k*x)/u])
            lhs=np.zeros((4,4),complex)
            rhs=np.zeros(4,complex)
            # exterior total = shell at b, shell = regular core at a
            lhs[:2,0]=trace(k0,1,b,hankel2,h2vp)
            rhs[:2]=-trace(k0,1,b,jv,jvp)
            for j,(F,D) in enumerate(((jv,jvp),(yv,yvp)),start=1):
                lhs[:2,j]=-trace(k1,p,b,F,D)
                lhs[2:,j]=trace(k1,p,a,F,D)
            lhs[2:,3]=-trace(k2,q,a,jv,jvp)
            colnorm=np.linalg.norm(lhs,axis=0)
            outgoing=np.linalg.solve(lhs/colnorm,rhs)[0]/colnorm[0]
            total+=(1 if n==0 else 2)*(-1)**n*outgoing
        result.append(-4j*total)
    return np.asarray(result)
def error(v,core,frequency):
    a=backscatter(core,frequency,32)
    b=backscatter(core,frequency,48)
    assert np.max(abs(a-b))<1.e-13
    ratio=v/b
    return dict(ref=[[x.real,x.imag] for x in b],first=[[x.real,x.imag] for x in v[0]],error=np.max(abs(ratio-1),axis=0).tolist(),
                db=np.max(abs(20*np.log10(abs(ratio))),axis=0).tolist(),
                deg=np.max(abs(np.angle(ratio,deg=True)),axis=0).tolist())
