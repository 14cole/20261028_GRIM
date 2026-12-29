"""Follow-up expectations. Independent normal-incidence impedance recurrence with arbitrary precision."""
from t3 import C,Z0
import math, numpy as np, mpmath as mp, json
from pathlib import Path
mp.mp.dps=85
cf=1/math.sqrt((4e-7*math.pi)*8.854187817e-12)
zf=math.sqrt(4e-7*math.pi/8.854187817e-12)
def recurrence(f,L,c=C,eta=Z0,rounded=False):
    z=0j
    for d,e,m in reversed(L):
        if not d:
            z=z/(1+eta*z/e)
            continue
        t=mp.mpf(.0254*d) if rounded else mp.mpf(254)*d/10000
        n=mp.sqrt(mp.mpc(e)*m)
        b=m/n
        tan=mp.j*mp.tan(2*mp.pi*mp.mpf(f)*mp.mpf(1e9)*n*t/c)
        z=b*(z+b*tan)/(b+z*tan)
    return complex((z-1)/(z+1))

def mref(f,layers):
    mp.mp.dps=85
    M=mp.eye(2)
    for d,e,m in layers:
        if d==0: A=mp.matrix([[1,0],[mp.mpf(Z0)/e,1]])
        else:
            z=m/mp.sqrt(mp.mpc(e)*m)
            k=2*mp.pi*mp.mpf(f)*10**9/C*mp.mpf(254)/10000*d*mp.sqrt(mp.mpc(e)*m)
            a,b=mp.cos(k),mp.j*mp.sin(k)
            A=mp.matrix([[a,z*b],[b/z,a]])
        M=M*A
    return complex((M[0,1]-M[1,1])/(M[0,1]+M[1,1]))

def pair(f,L):
    g=mref(f,L)
    assert abs(recurrence(f,L)-g)<1e-13
    return [f,L,g,recurrence(f,L,cf,zf,True)]
def generate():
    d=C/(4*10e9*.0254)
    A=[(d/4,16,1),(d,1,1)]
    data={'mirror':{},'cancel':{},'phase':{},'below':{}}
    for N in (3,4,5,6):
        loss=4/(np.pi*16**N)
        for r in (1.,.012,0.):
            L=A*N+[(d,1-1j*loss*r,1)]
            data['mirror'][f'{N}-{r}']=[9.37,10.41,pair(10.,L)]
    for N in range(4,15):
        L=A*N+A[::-1]*N+[(0,430.,1),(d,1,1)]
        data['cancel'][N]=pair(10.,L)
    for D in (3.5,6.9,6.999,7.001,7.2,8.4):
        a=d*2/np.pi*D
        for x in (1,100,1e4,1e6):
            L=[(a,-x,1/x),(a,x,-1/x),(d/2,1,1)]
            p=pair(10.,L)
            assert abs(p[2]-1j)<1e-12
            data['below'][str((D,x))]=p
    f=np.linspace(8.,9.,201)
    for depth in (.125,.187,.24,.27,.302,.36,.45,.5,.55,.625):
        # causal matched Lorentz below resonance. No echoes.
        e=1+1.7/(1-(f/12.)**2+1j*.004*f/12.)
        t=np.exp(-2j*np.pi*f*1e9/C*.0254*depth*e)
        u=np.exp(-2j*np.pi*f*1e9/C*.0254*depth*.81*e)
        assert abs(np.diff(np.unwrap(np.angle(t)))).max()<.1
        assert abs(t).min()>.7
        branch=round(f[0]*1e9/C*.0254*depth*e[0].real)
        data['phase'][str(depth)]=branch
        np.savez('cases/t3_lorentz'+str(depth)+'.npz',f=f,e=e,t=t,u=u)
    Path('cases/t3_follow.json').write_text(json.dumps(data,default=str,indent=1))
if __name__=='__main__':generate()
