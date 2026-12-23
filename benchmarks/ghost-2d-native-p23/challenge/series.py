"""Independent two-interface cylindrical series and forced compressed controls."""
import os,sys,hashlib,json
import numpy as np
from scipy import special as b
from pathlib import Path
eps=np.array([1.,3.4-.08j,100.],complex)
k=2*np.pi*1e9/299792458.*np.sqrt(eps)
r,s=.100,.045

def series(end):
    field=[]
    for beta in (eps,np.ones(3)):
        back=0j
        for n in range(end+1):
            def pair(region,radius,f,df):
                t=k[region]*radius
                return np.array([f(n,t),k[region]/beta[region]*df(n,t)])
            j=pair(0,r,b.jv,b.jvp)
            a=np.zeros((4,4),complex)
            a[:2,0]=pair(0,r,b.hankel2,b.h2vp)
            for col,(f,df) in enumerate(((b.jv,b.jvp),(b.yv,b.yvp)),start=1):
                a[:2,col]=-pair(1,r,f,df)
                a[2:,col]=pair(1,s,f,df)
            a[2:,3]=-pair(2,s,b.jv,b.jvp)
            scale=np.linalg.norm(a,axis=0)
            x=np.linalg.solve(a/scale,np.r_[-j,0j,0j])/scale
            back+=(-1)**n*(1 if n==0 else 2)*x[0]
        field.append(-4j*back)
    return np.array(field)

if __name__=='__main__':
    from pathlib import Path
    root=Path(sys.argv[1])
    exact=series(24)
    assert abs(exact-series(32)).max()<1e-13
    for name in ('cyl192','cyl384','cyl768'):
        for arm in ('ref','stock','near','far','both'):
            f=root/name/(arm+'.npy')
            if f.exists():
                x=np.load(f,allow_pickle=False)
                print(name,arm,*np.max(abs(x/exact-1),axis=0))
