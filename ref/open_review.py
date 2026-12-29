"""Part 2 independent cases. SI lengths, GHz, dB field magnitude."""
import numpy as np
from scipy.optimize import minimize_scalar
from .fields import k,db
from .mix import depol

freq=np.arange(11)*.05+11.75
host=2.9-.03j
fiber=1-60000j/(2*np.pi*freq*1e9*8.8541878128e-12)
a,b=depol(300.)
local=(host/(host+a*(fiber-host))+2*host/(host+b*(fiber-host)))/3
def objective(w):
    w=np.asarray(w)[...,None]
    e=((1-w)*host+w*local*fiber)/(1-w+w*local)
    z=1j*np.tan(k*freq*.00254*np.sqrt(e))/np.sqrt(e)
    return db((z-1)/(z+1))
def bench():
    grid=np.unique(np.r_[np.linspace(0,1,100001),np.geomspace(1e-10,1,50001)])
    scores=objective(grid).max(axis=1)
    j=scores.argmin()
    res=minimize_scalar(lambda w:objective(w).max(),bounds=grid[[j-1,j+1]],method='bounded',options=dict(xatol=1e-14))
    return grid[j],scores[j],res.x,res.fun,objective(res.x)
def binary(fun,lo,hi):
    """Endpoints, Chebyshev mesh, logarithmic distances to each edge, bracketed local minima."""
    t=np.geomspace(1e-9,.25,40)
    grid=np.unique(np.r_[t,1-t,.5-.5*np.cos(np.linspace(0,np.pi,193))])
    x=lo+grid*(hi-lo)
    vals=np.array([fun(v) for v in x])
    best=(vals.min(),x[vals.argmin()])
    for j in np.where((vals[1:-1]<=vals[:-2])&(vals[1:-1]<vals[2:]))[0]+1:
        res=minimize_scalar(fun,bounds=x[[j-1,j+1]],method='bounded',options=dict(xatol=1e-12))
        best=min(best,(res.fun,res.x))
    return best

def grid_db(L,q,f=10):
    """Normal PEC response, vectorized optical characteristic matrices."""
    d,e,m=1+.1*q[0],1+.05*q[1],1+.05*q[2]
    E,H=0,1
    for D,er,mr in reversed(L):
        u=np.sqrt((e*er)*(m*mr)+0j)
        delta=k*f*D*d*u
        c=np.cos(delta)
        s=1j*np.sin(delta)
        z=m*mr/u
        E,H=c*E+s*z*H,s/z*E+c*H
    return db((E-H)/(E+H))

def random_boxes(N=400):
    from .grid import box
    rng=np.random.default_rng(217403)
    for i in range(N):
        L=[(rng.uniform(.0005,.008),rng.uniform(1.5,16)-1j*rng.uniform(.01,3),rng.uniform(1,2)-1j*rng.uniform(.0,.5)) for _ in range(1+i%4)]
        q=rng.uniform(-1,1,(300,3))
        g=grid_db(L,np.array(sorted(set(box(3)))).T)
        y=grid_db(L,q.T)
        yield y.max()-g.max(),g.min()-y.min(),L,q[y.argmax()],g.max(),y.max()

def for_radius(d,e,radius,extra=0):
    from .body import back
    t=d*k*10
    x=radius*2*np.pi
    z=1j*np.tan(np.sqrt(e)*t)/np.sqrt(e)
    return float(db(back('Hz',x,t,e,1,z,extra))-db(back('Hz',x,t,e,1,extra=extra)))
