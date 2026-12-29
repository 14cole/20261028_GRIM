import numpy as np
from scipy.special import jv,jvp,hankel2,h2vp
from scipy.interpolate import CubicSpline
import itertools
C=299792458.
F=np.linspace(.90,1.10,200)
A=np.arange(721)*.5
TRAIN=np.r_[np.arange(0,200,8),199]
HOLD=(TRAIN[1:]+TRAIN[:-1])//2
def waves(f,r,e=None,nmax=70):
    x=f[None,:]*2e9*np.pi*r/C
    n=np.arange(nmax+1)[:,None]
    w=(2-(n==0))*(-1.)**n
    j,jp,h,hp=jv(n,x),jvp(n,x),hankel2(n,x),h2vp(n,x)
    def series(s,t):return 4j*(w*(s*j-t*jp)/(s*h-t*hp)).sum(0)
    if e is None:
        return np.column_stack([series(0,1),series(1,0)])
    y=x*np.sqrt(e)
    v=np.sqrt(e)*jvp(n,y)
    return np.column_stack([series(v/e,jv(n,y)),series(v,jv(n,y))])
def predict(s):
    return CubicSpline(TRAIN,s,axis=0)(np.arange(200))
def score(v,b):
    peak=np.max(abs(b),axis=1,keepdims=True)
    ok=abs(b)>=.01*peak
    d=np.where(ok,20*np.log10(np.maximum(abs(v),1e-150)/np.maximum(abs(b),1e-150)),0.)
    a=np.where(ok,abs(v-b)/peak,0.)
    return abs(d).max(),a.max()
def stress():
    from pathlib import Path
    rows=[]
    for half in [.10,.01,.001]:
        freq=np.linspace(1-half,1+half,200)
        for radius in np.arange(2,13)*.05:
            for eps,loss in itertools.product([2,4,6,8,10,12,16,25],[0,.0001]):
                e=eps*(1-1j*loss)
                s=waves(freq,radius,e)[:,None,:]
                ref=waves(freq,radius,e,85)[:,None,:]
                d,_=score(s,ref)
                assert d<.001
                v=predict(s[TRAIN])
                for p in [0,1]:
                    test=score(v[HOLD,:,p:p+1],s[HOLD,:,p:p+1])
                    db=20*np.log10(abs(v[:,0,p]/s[:,0,p]))
                    i=abs(db).argmax()
                    rows.append([half,radius,eps,loss,p,*test,db[i],freq[i],abs(s[i,0,p]),abs(v[i,0,p]),d])
    np.savetxt(Path(__file__).with_name('stress.csv'),rows,delimiter=',',header='half_span,radius,eps,loss_tangent,HH,hold_db,hold_relative,worst_db,GHz,exact,interpolated,convergence_db')
    z=np.array(rows).reshape(-1,2,12)
    good=(z[:,:,5].max(1)<=.25)&(z[:,:,6].max(1)<=.002)
    misses=good&(abs(z[:,:,7]).max(1)>.5)
    print(len(z),sum(good),sum(misses),'max refinement',z[:,:,-1].max())
    if misses.any():print(z[misses][abs(z[misses,:,7]).max(axis=1).argmax()])
if __name__=='__main__':stress()
