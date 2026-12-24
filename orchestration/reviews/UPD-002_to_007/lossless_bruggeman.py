"""UPD-006 Bruggeman: both materials exactly lossless, one with negative real part. Own polynomial, own limit."""
import numpy as np
from numpy.polynomial import polynomial as P
from ibc.compute import combine_mix
try: from ibc.particle_shape import ParticleShape as S
except ImportError: S=None
def N(a):  # flake a:1, oblate closed form
    r=1/a; e=np.sqrt(1-r*r); return (1-r*np.arcsin(e)/e)/(e*e)
def refroot(h,z,f,a,loss=1e-9):
    z=z-1j*abs(z)*loss; n=N(a); T=[(1-f,1/3,h),(f/3,n,z),(2*f/3,(1-n)/2,z)]; poly=np.zeros(1)
    for i,(w,q,v) in enumerate(T):
        p=np.array([w*v,-w])
        for j,(w2,q2,v2) in enumerate(T):
            if i!=j: p=P.polymul(p,[q2*v2,1-q2])
        poly=P.polyadd(poly,p)
    return [r for r in P.polyroots(poly) if r.imag<0 and np.angle(r)>np.angle(z)-1e-12]
def app(h,z,f,a,q='eps'):
    o=[[1+0j],[1+0j]]; cols=[[complex(h)],[complex(z)]]; sh=[S(),S('flake',a)] if a>1 else None
    kw={} if sh is None else {'shapes':sh}
    t=combine_mix([1.],cols,o,[1-f,f],'bruggeman',**kw) if q=='eps' else combine_mix([1.],o,cols,[1-f,f],'bruggeman',**kw); return (t.eps_r if q=='eps' else t.mu_r)[0]
print('spheres, filler -39.29:',app(2.436,-39.29,.153,1))
if S:
    for h,z,f,a in ((2.436,-39.29,.153,77.7),(3,-20,.1,20),(1,-.5,.3,10)):
        print(f'host {h} filler {z} f={f} flake {a}:1  loss 0 ->',app(h,z,f,a),'| loss 1e-9 ->',app(h,z-1j*abs(z)*1e-9,f,a),'| own root',refroot(h,z,f,a))
    print('as mu: ',app(1,-.5,.3,10,'mu'))
    rng=np.random.default_rng(1); bad=n=0
    for i in range(300):
        h,z,f,a=rng.uniform(1,10),-10**rng.uniform(0,2),rng.uniform(.02,.98),10**rng.uniform(.3,3); g=refroot(h,z,f,a)
        if len(g)!=1: continue
        n+=1
        try: bad+=abs(app(h,z,f,a)-g[0])>1e-3*abs(g[0])
        except ValueError: err=globals().get("err",0)+1
    print("wrong",bad,"refused",globals().get("err",0),"of",n)
