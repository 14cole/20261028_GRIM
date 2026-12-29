"""Known solution and reference laws. Angles are looks from the target."""
import numpy as np
from scipy.special import jv,jvp,hankel2,h2vp
def relative(a,b):
    return float(np.max(abs(a-b))/np.max(abs(b)))
def identities(B):
    p=np.mean(abs(B)**2,axis=1)/4
    coarse=np.mean(abs(B[:,::2])**2,axis=1)/4
    q=np.roll(B,B.shape[1]//2,axis=1).diagonal().imag
    return dict(reciprocity=relative(B,B.T),energy=relative(q,p),angle_change=relative(coarse,p))
def exact(n,order,pol):
    u=np.arange(n)*2*np.pi/n
    m=np.arange(-order,order+1)
    f,g=(jvp,h2vp) if pol=='VV' else (jv,hankel2)
    c=-f(m,.5)/g(m,.5)
    return -4j*np.sum(((-1.)**m*c)*np.exp(1j*m*(u[:,None]-u[None,:])[:,:,None]),axis=2)
def control(B):
    y=B.copy()
    y[0,1]+=.01*np.max(abs(B))
    rev=identities(y)['reciprocity']
    power=identities(B*1.03)['energy']
    move=relative(B*1.001,B)
    return dict(reciprocity=rev,energy=power,move=move)
if __name__=='__main__':
    for pol in ('VV','HH'):
        u=exact(24,12,pol)
        v=exact(48,24,pol)
        print(pol,relative(u,v[::2,::2]),identities(u),identities(v),control(u))
        assert max([*identities(u).values(),*identities(v).values(),relative(u,v[::2,::2])])<1e-5
        bad=control(u)
        assert bad['reciprocity']>.005 and bad['energy']>.02 and bad['move']>.0001
