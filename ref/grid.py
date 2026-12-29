from .fields import *
from itertools import product
from scipy.optimize import differential_evolution
F=[8,9,10,11,12]
mat=[(3-.2j,1),(12-2j,1.5-.3j)]
def box(n):
    yield from product([-1.,1.],repeat=n)
    for i in range(n):
        for t in np.linspace(-1,1,9):
            a=[0.]*n
            a[i]=t
            yield tuple(a)
def point(ds=(.04,.08),q=(0,0,0),angle=0,pol='TE',f=F):
    # inches, +/-10% d, +/-20% epsilon, +/-5% mu
    L=[(.0254*d*(1+.1*q[0]),e*(1+.2*q[1]),m*(1+.05*q[2])) for d,(e,m) in zip(ds,mat)]
    return db([fields(L,v,angle,pol,True)[0] for v in f])
def grid():
    for ds in product([.02,.04,.06,.08,.10],repeat=2):
        pts=np.array([point(ds,q) for q in sorted(set(box(3)))])
        thick=np.array([point(ds,angle=a,pol=p) for a in (0,60) for p in ('TE','TM')])
        indep=np.array([point(np.array(ds)*(1+.1*np.array(t))) for t in product([-1,0,1],repeat=2)])
        yield (*ds,point(ds).mean(),point(ds).max(),thick.max(),pts.mean(1).max(),pts.mean(1).mean(),
               (pts+5).max(),(indep+5).max(),np.mean(indep.max(1)>-5))
def hunt():
    for sign in [1,-1]:
        fun=lambda q:sign*point((.24,.16),q,f=[10])[0]
        opt=differential_evolution(fun,[(-1,1)]*3,seed=92,tol=1e-9)
        yield sign,opt.x,sign*opt.fun,sign*min(fun(q) for q in box(3))
