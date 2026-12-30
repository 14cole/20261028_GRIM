from model import *
from pathlib import Path
here=Path(__file__).resolve().parent
for name,r in [('small',.01),('large',.48)]:
    def load(kind):
        v=np.load(here/f'{name}_{kind}.npy')
        assert v.shape==(721,1,200,2)
        return v[:,0].transpose(1,0,2)
    b=load('full')
    t=load('trial')
    ref=waves(F,r)[:,None,:]
    ref2=waves(F,r,nmax=85)[:,None,:]
    assert score(ref2,ref)[0]<.001
    print(name,'full vs smooth analytic',score(b,ref))
    print(name,'trial vs smooth analytic',score(t,ref))
    print(name,'trial vs full',score(t,b),'amplitude fault',score(1.1*b,b))
    assert score(1.1*b,b)[0]>.5
    for j,pol in enumerate(['VV','HH']):
        e=20*np.log10(abs(t[:,:,j]/b[:,:,j]))
        i,l=np.unravel_index(abs(e).argmax(),e.shape)
        h=b[i,:,j]
        print(pol,'worst',F[i],A[l],e[i,l],20*np.log10(abs(h[l])/max(abs(h))),100*abs(t[i,l,j]-h[l])/max(abs(h)))
