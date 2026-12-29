"""Synthetic models and independent P1 FEM. Coordinates in m, +iwt."""
import numpy as np
import triangle
from scipy.special import jv,jvp,hankel2,h2vp,j1
from scipy.sparse import coo_matrix, bmat, eye, vstack, csc_matrix
from scipy.sparse.linalg import splu
from numpy import pi, exp, sin, cos

k=2*pi*1e9/299792458
eta=376.7303134
inc=np.array([17.,73.,139.])
rx=np.array([17.,73.,139.,193.,253.,319.])
media={0:(1,1),1:(2.4-.09j,1.12-.02j),2:(3.1-.03j,1),3:(2,1)}
laws={0:lambda s:0*s,1:lambda s:0*s+97+19j,
      2:lambda s:50+10j+(200-40j)*s,
      3:lambda s:50+10j+(200-40j)*.5*(1-cos(pi*s)),
      4:lambda s:exp((1-s)*np.log(50+10j)+s*np.log(250-30j))}
def loop(x,y):
    return np.array([[-x,-y],[-x,y],[x,y],[x,-y],[-x,-y]])
def circle(n):
    t=np.linspace(0,-2*pi,n+1)
    p=.05*np.c_[cos(t),sin(t)]
    p[-1]=p[0]
    return p
box=loop(.062,.037)
core=loop(.027,.018)
rng=np.random.default_rng(29122026)
def polygon(n):
    t=np.arange(n)*(-2*pi/n)
    p=rng.uniform(.042,.078,(n,1))*np.c_[cos(t),sin(t)]
    return np.vstack([p,p[0]])
# (boundary type, surface, positive medium, negative medium, polyline)
pec=lambda p:(2,0,0,0,p)
bulk=lambda p:(3,0,1,0,p)
b=np.insert(box,3,[.062,0],axis=0)
cases={'box':[pec(box)],'ibc':[(2,1,0,0,box)],
       'random7':[pec(polygon(7))],'random9':[bulk(polygon(9))],
       'bulk':[bulk(box)],'back':[bulk(box),(4,0,1,0,core)],
       'backZ':[bulk(box),(4,1,1,0,core)],
       'nested':[bulk(box),(5,0,1,2,core)],
       'join':[bulk(np.array([[0,-.037],*box[:2],[0,.037]])),
               (3,0,2,0,np.array([[0,.037],*box[2:4],[0,-.037]])),
               (5,0,1,2,np.array([[0,-.037],[0,.037]]))],
       'touch':[pec(b),(1,1,0,0,np.array([[.062,0],[.113,0]]))],
       'thin':[(3,0,3,0,loop(.06,.00025))]}
for i in (1,2,3,4):
    cases['sheet'+str(i)]=[(1,i,0,0,np.array([[-.06,0],[.06,0]]))]

def exact(nu,ang,obs):
    m=np.arange(-30,31)
    z=k*.05
    a=-[jv,jvp][nu](m,z)/[hankel2,h2vp][nu](m,z)
    return 2*exp(1j*pi/4)/np.sqrt(k)*np.sum(a*(-1.)**m*exp(1j*m*np.deg2rad(obs[:,None,None]-ang[:,None])),axis=-1)

def fem(name,te,h,ang=inc,obs=rx):
    seg=cases[name] if name!='circle' else [pec(circle(int(.45/h)))]
    R=.15
    N=int(np.ceil(2*pi*R/h))
    t=2*pi*np.arange(N)/N
    nodes={tuple(p):i for i,p in enumerate(R*np.c_[cos(t),sin(t)])}
    lines=[[i,(i+1)%N] for i in range(N)]
    marks=[1]*N
    regions=[[0,.13,0,0]]
    holes=[]
    for i,(typ,law,pos,neg,p) in enumerate(seg):
        points=[value for start,end in zip(p,p[1:]) for value in
                np.linspace(start,end,max(1,int(np.ceil(np.linalg.norm(end-start)/h))),endpoint=False)]
        ids=[nodes.setdefault(tuple(v),len(nodes)) for v in points+[p[-1]]]
        lines.extend(zip(ids,ids[1:]))
        marks.extend([i+2]*(len(ids)-1))
        if typ in (2,4): holes.append([0,0])
        if typ==3:
            x,y=(0,.029) if name in ('back','backZ','nested') else ((-.03 if pos==1 else .03),0) if name=='join' else (0,0)
            regions.append([x,y,pos,0])
        if typ==5 and name=='nested': regions.append([0,0,neg,0])
    inp=dict(vertices=list(nodes),segments=lines,segment_markers=marks,regions=regions)
    if holes: inp['holes']=holes
    mesh=triangle.triangulate(inp,f'pq28a{h*h*.4:.12f}AYQ')
    v=mesh['vertices']
    tri=mesh['triangles'].copy()
    q=v[tri]
    props=np.array([media[int(i)] for i in mesh['triangle_attributes'].ravel()])
    a=1/props[:,int(not te)]
    mass=props[:,int(te)]
    d=np.roll(q,1,axis=1)-np.roll(q,-1,axis=1)
    A=(d[:,1,0]*d[:,2,1]-d[:,2,0]*d[:,1,1])/2
    assert A.min()>0
    local=(d@d.transpose(0,2,1))*(a/(4*A))[:,None,None]-(mass*A*k*k/12)[:,None,None]*(1+np.eye(3))
    parts=[]
    fixed=[]
    for i,(typ,law,pos,neg,p) in enumerate(seg):
        if typ not in (1,2,4): continue
        edge=mesh['segments'][mesh['segment_markers'].ravel()==i+2].copy()
        L=np.linalg.norm(np.diff(v[edge],axis=1)[:,0],axis=1)
        if not law:
            if not te: fixed.extend(np.unique(edge))
            continue
        s=(v[edge].mean(axis=1)[:,0]-p[0,0])/(p[-1,0]-p[0,0]) if typ==1 else np.zeros(len(L))
        z=laws[law](s)/eta
        B=(1+np.eye(2))[None]*(1j*k*L*(z if te else 1/z)/6)[:,None,None]
        if typ==1 and te:
            # Independent traces on two sides. Free tips remain welded.
            idx=np.unique(edge)
            idx=idx[(v[idx,0]<p[-1,0]) & ((v[idx,0]>p[0,0]) | (name=='touch'))]
            dup=np.arange(len(v))
            dup[idx]=len(v)+np.arange(len(idx))
            v=np.vstack([v,v[idx]])
            lower=q[:,:,1].mean(axis=1)<0
            tri[lower]=dup[tri[lower]]
            edge=np.c_[edge,dup[edge]]
            B=np.kron([[1,-1],[-1,1]],B)
        parts.append((edge,B))
    parts.append((tri,local))
    # Discrete angular Fourier DtN at outer nodes.
    m=np.fft.fftfreq(N,1/N).round().astype(int)
    U=exp(1j*np.outer(t,m))
    low=abs(m)<22
    l=m[low]
    z=k*R
    dn=-abs(m).astype(complex)/R
    dn[low]=k*h2vp(l,z)/hankel2(l,z)
    ds=2*pi*R/N
    # Eliminate only first 43 harmonics via auxiliary unknowns.
    # Evanescent high orders use a local Robin closure.
    rho=-22/R
    parts.append((np.arange(N)[:,None],np.full((N,1,1),-ds*rho)))
    def entry(j):
        return np.concatenate([np.broadcast_to(f[:,:,None] if j==0 else f[:,None,:],b.shape).ravel() for f,b in parts])
    K=coo_matrix((np.concatenate([b.ravel() for f,b in parts]),(entry(0),entry(1))),shape=(len(v),)*2).tocsc()
    J=1j**l[:,None]*exp(-1j*np.outer(l,np.deg2rad(ang)))
    rhs=np.zeros((len(v),len(ang)),complex)
    rhs[:N]=ds*U[:,low]@((k*jvp(l,z)-dn[low]*jv(l,z))[:,None]*J)
    keep=np.delete(np.arange(len(v)),fixed)
    P=vstack([csc_matrix(U[:,low]),csc_matrix((len(keep)-N,len(l)))])
    matrix=bmat([[K[keep,:][:,keep],P],[P.conj().T, csc_matrix(np.diag(N/ds/(dn[low]-rho)))]],format="csc")
    X=splu(matrix,permc_spec="COLAMD",diag_pivot_thresh=.001).solve(np.vstack([rhs[keep],np.zeros_like(J)]))
    c=(U[:,low].conj().T@X[:N]/N-jv(l,z)[:,None]*J)/hankel2(l,z)[:,None]
    return 2*exp(1j*pi/4)/np.sqrt(k)*(exp(1j*np.outer(np.deg2rad(obs),l))@(1j**l[:,None]*c))

# Maxwell far field with sqrt(4 pi) normalization. Revolution axis x.
def profile(name,n=32):
    x=np.linspace(-.065,.065,n+1)
    r=.042*(1-(x/.065)**2)
    if name=='cone': r=.042*(.065-x)/.13
    if name in ('flat','shell'): r[:]=.042
    return np.c_[x,r]
def born(p,theta,order,inner=0):
    u,w=np.polynomial.legendre.leggauss(order)
    x,r=p.T
    X=x[:-1,None]+np.diff(x)[:,None]*(1+u)/2
    R=r[:-1,None]+np.diff(r)[:,None]*(1+u)/2
    a=np.deg2rad(theta)
    Q=2*k*sin(a)
    disk=lambda r:pi*r*r if abs(Q)<1e-10 else 2*pi*r*j1(Q*r)/Q
    return k*k/np.sqrt(4*pi)*np.sum(np.diff(x)[:,None]*w/2*exp(2j*k*X*cos(a))*(disk(R)-disk(inner)))
if __name__=='__main__':
    for te in [0,1]:
        sol=exact(te,inc,rx)
        for h in [.008,.004,.002]:
            out=fem('circle',te,h)
            print('PEC',te,h,abs(out-sol).max()/abs(sol).max(),out[0,0],sol[0,0])
    radius=.05
    z=2*k*radius
    control=k*k/np.sqrt(4*pi)*4*pi*radius**3*(sin(z)-z*cos(z))/z**3
    for n in [8,32,128,512]:
        t=np.linspace(0,pi,n+1)
        print('sphere',n,control,[born(radius*np.c_[-cos(t),sin(t)],a,12) for a in [0,37,90]])
    for n in [2,4,8,16]:
        print('cone',n,born(profile('cone',1),38,n))
