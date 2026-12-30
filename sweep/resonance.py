from model import *
from scipy.special import yv,yvp,jn_zeros
from scipy.optimize import brentq
from pathlib import Path
freq=np.linspace(.99,1.01,200)
def tuned(m,eps):
    s=np.sqrt(eps)
    def f(x):return yvp(m,x)*jv(m,s*x)-s*yv(m,x)*jvp(m,s*x)
    x=brentq(f,m/s,jn_zeros(m,1)[0]/s,xtol=5.e-15)
    return x*C/(2e9*np.pi*freq[101])
def match(f,r,e):
    # Solve for the scattered coefficient and interior amplitude of each harmonic.
    x=2e9*np.pi*r*f/C
    n=np.arange(46)[:,None]
    s=np.sqrt(e)
    H=hankel2(n,x)
    E=jv(n,s*x)
    G=h2vp(n,x)
    J=jv(n,x)
    JP=jvp(n,x)
    P=s*jvp(n,s*x)
    t=np.maximum(abs(E),abs(P))
    out=[]
    for beta in [e,1]:
        M=np.empty(J.shape+(2,2),complex)
        M[...,0,0]=H/abs(H)
        M[...,1,0]=G/abs(H)
        M[...,0,1]=-E/t
        M[...,1,1]=-P/(beta*t)
        col=-np.stack((J,JP),axis=-1)[...,None]
        a=np.linalg.solve(M,col)[...,0,0]/abs(H)
        out.append(-4j*np.sum((2-(n==0))*(-1.)**n*a,axis=0))
    return np.column_stack(out)
def evaluate(m,eps,loss,verify=False):
    r=tuned(m,eps)
    e=eps*(1-1j*loss)
    b=waves(freq,r,e,32)[:,None,:]
    v=predict(b[TRAIN])
    check=score(v[HOLD],b[HOLD])
    db=20*np.log10(abs(v/b))
    j,_,p=np.unravel_index(abs(db).argmax(),db.shape)
    confirm=0.
    if verify or (check[0]<=.25 and check[1]<=.002 and abs(db[j,0,p])>.5):
        confirm=score(match(freq,r,e)[:,None,:],b)[0]
    return [m,eps,loss,r,*check,j,p,db[j,0,p],freq[j],abs(v[j,0,p]),abs(b[j,0,p]),100*abs(v[j,0,p]/b[j,0,p]-1),confirm]
def main():
    rows=np.array([evaluate(m,e,t) for m,e,t in itertools.product(range(8,17),[4,5.8,10],[0,1e-6,1e-5,1e-4])])
    np.savetxt(Path(__file__).with_name('alias.csv'),rows,delimiter=',',header='order,eps,loss,radius,hold_db,hold_relative,index,HH,signed_db,GHz,predicted,actual,complex_percent,matching_db')
    accept=(rows[:,4]<=.25)&(rows[:,5]<=.002)
    miss=accept&(abs(rows[:,8])>.5)&(rows[:,-1]<.001)
    print('cases',len(rows),'accepted',sum(accept),'resolved misses',sum(miss),'unresolved misses',sum(accept&(abs(rows[:,8])>.5)&~miss))
    for t in np.unique(rows[:,2]):
        group=rows[miss&(rows[:,2]==t)]
        if len(group):print('loss tangent',t,'n',len(group),'worst',group[np.argmax(abs(group[:,8]))])
if __name__=='__main__':main()
