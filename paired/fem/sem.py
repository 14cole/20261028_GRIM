"""Tensor spectral elements, static condensation and aperture reciprocity. No GHOST imports."""
from pathlib import Path
import numpy as np, json
from scipy import linalg as la
from scipy.special import roots_jacobi, eval_legendre
from functools import lru_cache
here=Path(__file__).resolve().parent
cases=json.loads((here.parent/'cases.json').read_text())
angles=np.arange(0.,181.,5.)
def solve(A,b):
    return la.solve(A,b,assume_a='gen',check_finite=True)
@lru_cache(None)
def gll(p):
    t=np.r_[-1.,roots_jacobi(p-1,1,1)[0],1.]
    a=eval_legendre(p,t)
    W=2/((p+1)*p*a*a)
    D=(a[:,None]/a)/(t[:,None]-t[None,:]+np.eye(p+1))
    D[np.diag_indices(p+1)]-=D.sum(1)
    return t,W,D
class Axis:
    def __init__(self,e,p,loss=None):
        assert (np.diff(e)>0).all()
        t,W,D=gll(p)
        n=p*(len(e)-1)+1
        self.n=n
        x=np.empty(n)
        typ=complex if loss else float
        K=np.zeros((n,n),typ)
        M=np.zeros(n,typ)
        for i,(a,b) in enumerate(zip(e,e[1:])):
            s=slice(i*p,(i+1)*p+1)
            h=(b-a)/2
            x[s]=a+(1+t)*h
            x[s][-1]=b
            jac=h if not loss else h*loss(x[s])
            M[s]+=W*jac
            K[s,s]+=D.T@((W/jac)[:,None]*D)
        self.x=x
        self.m=M
        self.K=K
        self.j=np.arange(1,n-1)
        self.b=np.array([0,n-1])
        v=np.sqrt(M[1:-1])
        A=K[1:-1,1:-1]/v[:,None]/v
        # Invert the SPD Dirichlet stiffness with the elementwise discrete
        # static Green function. Low modes stay accurate on extreme grading.
        if loss:
            w,V=la.eig(A)
            V/=np.sqrt(np.sum(V*V,axis=0))
            self.lam=w
        else:
            a=x[1:-1]-x[0];L=x[-1]-x[0]
            G=np.minimum(a[:,None],a)-np.outer(a,a)/L
            # Within an element, replace the continuum Green function by
            # the inverse of its interior Dirichlet stiffness, with the
            # linear interpolation of the two endpoint values unchanged.
            Dint=D[:,1:-1]
            G0=la.inv(Dint.T@(W[:,None]*Dint))
            u=t[1:-1]+1
            diff=G0-(np.minimum(u[:,None],u)-np.outer(u,u)/2)
            for i,h in enumerate(np.diff(e)/2):
                ids=slice(i*p,(i+1)*p-1)
                G[ids,ids]+=h*diff
            w,V=la.eigh(G*v[:,None]*v,driver='evd')
            self.lam=1/w
        self.P=v[:,None]*V
        self.F=(K[self.b,1:-1]/v)@V

def dtn(x,y,k2):
    # Boundary order y=0 then y=end (both full), x=0 then x=end (interior).
    n=x.n
    m=y.n-2
    S=np.zeros((2*(m+n),)*2,complex)
    H=[np.arange(n)+z*n for z in range(2)]
    V=[np.arange(m)+2*n+z*m for z in range(2)]
    W=1/(x.lam[:,None]+y.lam-k2)
    for i in range(2):
        hi,vi=H[i],V[i]
        S[np.ix_(hi,hi)]+=y.m[y.b[i]]*(x.K-np.diag(k2*x.m))
        S[np.ix_(vi,vi)]+=x.m[x.b[i]]*(y.K[1:-1,1:-1]-np.diag(k2*y.m[1:-1]))
        for j in range(2):
            hj,vj=H[j],V[j]
            S[hi,hj]+=x.m*y.K[y.b[i],y.b[j]]
            S[vi,vj]+=y.m[1:-1]*x.K[x.b[i],x.b[j]]
            S[hi[x.b[j]],vj]=y.K[y.b[i],1:-1]*x.m[x.b[j]]
            S[np.ix_(hi[1:-1],vj)]=-(x.P*x.F[j])@W@(y.P*y.F[i]).T
            S[np.ix_(vj,hi)]=S[np.ix_(hi,vj)].T
            S[np.ix_(hi[1:-1],hj[1:-1])]-=(x.P*(W@(y.F[i]*y.F[j])))@x.P.T
            S[np.ix_(vi,vj)]-=(y.P*(W.T@(x.F[i]*x.F[j])))@y.P.T
    return (S+S.T)/2

def exterior(x,y,z,k):
    # Four side rectangles out along z and four corner squares.
    top=np.arange(x.n)
    bottom=top+x.n
    left=np.r_[bottom[0],2*x.n+np.arange(y.n-2),top[0]]
    right=np.r_[bottom[-1],2*x.n+y.n-2+np.arange(y.n-2),top[-1]]
    N=2*(x.n+y.n-2)
    R=N+np.arange(8*(z.n-2)).reshape(8,z.n-2)
    S=np.zeros((N+R.size,)*2,complex)
    for a,b,axis,i in [(top,bottom,x,0),(left,right,y,4)]:
        A=dtn(axis,z,k*k)
        idx=np.r_[:axis.n,2*axis.n:len(A)]
        for ids in [np.r_[a,R[i],R[i+1]],np.r_[b,R[i+2],R[i+3]]]:
            S[np.ix_(ids,ids)]+=A[np.ix_(idx,idx)]
    A=dtn(z,z,k*k)
    idx=np.r_[:z.n-1,2*z.n:3*z.n-2]
    for c,i,j in [(top[0],5,0),(top[-1],7,1),(bottom[0],4,2),(bottom[-1],6,3)]:
        ids=np.r_[c,R[i],R[j]]
        S[np.ix_(ids,ids)]+=A[np.ix_(idx,idx)]
    E=S[:N,:N]-S[:N,N:]@solve(S[N:,N:],S[N:,:N])
    return (E+E.T)/2,(top,bottom,left,right)

def traces(x,y,sides,k,deg):
    top,bottom,left,right=sides
    N=2*(x.n+y.n-2)
    p=np.zeros((N,len(deg)),complex);q=np.zeros_like(p)
    a=np.deg2rad(deg)
    c,s=np.cos(a),np.sin(a)
    for ids,xx,yy,normal,w in [(top,x.x,y.x[-1],-s,x.m),(bottom,x.x,y.x[0],s,x.m),
                               (left,x.x[0],y.x,c,y.m),(right,x.x[-1],y.x,-c,y.m)]:
        p[ids]=np.exp(1j*k*(np.outer(xx,c)+np.outer(yy,s)))
        q[ids]+=1j*k*normal*w[:,None]*p[ids]
    return p,q
def cavity(mx,my,k2,eps,mu):
    A=dtn(mx,my,k2)
    m=mx.n
    H=A[1:m-1,1:m-1]/mu
    V=(A[:m,:m]-A[:m,m:]@solve(A[m:,m:],A[m:,:m]))/eps
    return H,V

def graded(L,h,first,ratio=.25):
    """Distances from zero to length L with grading at zero."""
    if first>=L:return np.array([0.,L])
    g=first*ratio**(-np.arange(64))
    g=g[g<min(.8*L,h)]
    if not len(g):g=np.array([min(.45*L,h)])
    n=max(1,int(np.ceil((L-g[-1])/h)))
    return np.r_[0.,g,np.linspace(g[-1],L,n+1)[1:]]
def interval(a,b,h,l,r):
    return np.unique(np.r_[a+graded((b-a)/2,h,l)[:-1],b-graded((b-a)/2,h,r)[::-1]])
def axes(d,f,order,lev):
    W,H,off,w,dep,e1,e2=d[:7]
    k=2*np.pi*f/299.792458
    wave=2*np.pi/k
    h=.24*wave
    start=.085*wave*.25**lev
    near=w*.33*.25**(lev-1)
    gapL,gapR=off-w/2,off+w/2
    slot=interval(-w/2,w/2,w,near,near)
    x=Axis(np.r_[interval(-W/2,gapL,h,start,near)[:-1],slot+off,interval(gapR,W/2,h,near,start)[1:]],order)
    y=Axis(interval(-H/2,H/2,h,start,start),order)
    thickness=(1.1+.1*lev)*wave
    z0=.31*wave
    ze=np.r_[graded(z0,h,start),z0+np.linspace(0,thickness,7+lev)[1:]]
    z=Axis(ze,order,lambda xx:1-4j*(np.maximum(0,xx-z0)/thickness)**2)
    mx=Axis(slot,order)
    my=Axis(graded(dep,h/max(1,np.sqrt(abs(e1+1j*e2))),near),order)
    ids=np.flatnonzero((x.x>=gapL-w*1e-11)&(x.x<=gapR+w*1e-11))
    assert len(ids)==mx.n
    return k,x,y,z,mx,my,ids
def compute(d,f,order,lev,deg=angles):
    k,x,y,z,mx,my,ids=axes(d,f,order,lev)
    E,sides=exterior(x,y,z,k)
    p,q=traces(x,y,sides,k,deg)
    b=E@p-q
    U=solve(E,np.column_stack([b,np.eye(len(E))[:,ids]]))
    v0=U[:,:len(deg)]
    G=U[ids,len(deg):]
    u=v0[ids]
    im=ids[1:-1]
    plain=np.array([np.sum(b*p,axis=0),np.sum(b*(p-v0),axis=0)])
    def diff(eps):
        H,V=cavity(mx,my,k*k*eps,eps,1.)
        w=solve(E[np.ix_(im,im)]+H,b[im])
        v=solve(np.eye(len(G))+G@V,u)
        return np.array([-np.sum(b[im]*w,axis=0),np.sum(u*(V@v),axis=0)])
    filled=diff(d[5]+1j*d[6])
    empty=diff(1.)
    return dict(plain=plain,filled=filled,empty=empty,angles=deg,order=order,lev=lev,f=f,unknowns=np.array([x.n,y.n,z.n,mx.n,my.n]))
if __name__=='__main__':
    import sys,time
    for arg in sys.argv[1:]:
        case,f,p,l=arg.split(':')
        t=time.perf_counter()
        d=compute(cases[case],float(f),int(p),int(l))
        print(case,f,p,l,d['unknowns'],'seconds',time.perf_counter()-t,flush=True)
        for key in ['plain','filled','empty']:print(key,d[key][:,[0,18]],flush=True)
