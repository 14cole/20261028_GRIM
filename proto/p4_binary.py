"""Deterministic one-dimensional trial design. Run in refenv."""
import numpy as np
import json
def shares(n,x,lo=0.,hi=1.):
    if hi==lo: return [lo]
    if n<2: raise ValueError('Two distinct endpoints need at least two samples.')
    a=[lo,hi]
    def fresh(v): return all(abs(y-v)>1e-10 for y in a)
    if n>2 and lo<x<hi and fresh(x): a.append(x)
    m=n-1
    near=np.geomspace(1e-5,.5,m//4+1)[:-1]
    for t in np.r_[np.linspace(0.,1.,m-2*len(near)),near,1-near]:
        v=lo+(hi-lo)*t
        if fresh(v):a.append(v)
    while len(a)<n:
        u=sorted(a)
        j=np.argmax(np.diff(u))
        v=(u[j]+u[j+1])/2
        if not fresh(v):break
        a.append(v)
    return a
if __name__=='__main__':
    f=json.load(open('cases/open.json'))
    k=2*np.pi*f['f']*f['d']*.0254/.299792458
    for target,n in [(1,2),(.75,4),(.75,6),(.75,20),(.75,400)]:
        a=np.array(shares(n,.5))
        assert len(set(a))==n and min(a)==0 and max(a)==1
        e=1.5+a*(complex(*f['e'])-1.5)/target
        z=1j*np.tan(k*np.sqrt(e))/np.sqrt(e)
        r=20*np.log10(np.abs((z-1)/(z+1)))
        print(target,n,a[r.argmin()],r.min())
    for n in range(2,101):
        for x in [.1,.3,.5,.9]:
            a=shares(n,x,.1,.9)
            assert len(set(a))==n and min(a)==.1 and max(a)==.9
