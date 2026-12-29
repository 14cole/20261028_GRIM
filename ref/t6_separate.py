"""Isolate contact as a confounder in the blind Looyenga example."""
from t6 import effective,reflection
from pathlib import Path
import numpy as np, json
r=(.120452880859375/(36*4*np.pi/3))**(1/3)
def centers(seed):
    gen=np.random.default_rng(seed)
    pts=[]
    for _ in range(100000):
        x=gen.random(3)
        if not pts or min(np.linalg.norm((pts-x+.5)%1-.5,axis=1))>2*r+0.055:
            pts.append(x)
        if len(pts)==36:return np.array(pts)
    raise AssertionError
f=np.arange(8.,12.01,.25)
out=[]
for seed in [100983,299173]:
    pts=centers(seed)
    dist=np.linalg.norm((pts[:,None,:]-pts[None,:,:]+.5)%1-.5,axis=2)
    gap=min(dist[dist>0])-2*r
    for N in [32,48]:
        assert gap>np.sqrt(3)/N
        g=(np.arange(N)+.5)/N
        inside=np.zeros((N,)*3,bool)
        for x in pts:
            a,b,c=(((g[None,:]-x[:,None]+.5)%1-.5)**2)
            inside|=(a[:,None,None]+b[None,:,None]+c[None,None,:]<r*r)
        T=effective(inside,25); U=effective(inside,5)
        e=(2.1-.31j)*T.trace()/3
        m=(1-.12j)*U.trace()/3
        z=np.sqrt(m/e)
        rho=(z-1)/(z+1)
        ph=np.exp(-4j*np.pi*f*1e9*np.sqrt(m*e)*.33*.0254/299792458)
        assert np.max(abs((rho-ph)/(1-rho*ph)-reflection(e,m,f,.33)))<1e-12
        db=20*np.log10(abs(reflection(e,m,f,.33)))
        out.append(dict(seed=seed,N=N,gap=gap,kind='sphere',fraction=inside.mean(),contrast=25,
                        eps_multiplier=T.tolist(),mu_multiplier=U.tolist(),db=db.tolist()))
        print(seed,N,gap,inside.mean(),e,m,db[-1],flush=True)
Path('cases/t6_separate.json').write_text(json.dumps(out,indent=1))
