"""Full, closed quadrilateral PEC surface. Dimensions in meters."""
import numpy as np
from collections import defaultdict

def rotate(q,j):
    c,s=[(1,0),(0,1),(-1,0),(0,-1)][j%4]
    return q@np.array([[c,s,0],[-s,c,0],[0,0,1]])

def skin(z):
    r=.1016; length=.6096; rho=(length**2+r**2)/(2*r)
    return np.where(z<=.254,r*(2+z/.254)/3,np.where(z<1.8288,r,
        np.maximum(0.,r+np.sqrt(rho*rho-(z-1.8288)**2)-rho)))

def strip(profile,M,start):
    """Cell (i,l). u increases in azimuth, v along the generating contour."""
    r,z=profile.T
    theta=np.arange(M)*2*np.pi/M+np.deg2rad(start)
    p=np.stack([np.cos(theta[:,None])*r,np.sin(theta[:,None])*r,np.broadcast_to(z,(M,len(z)))],2)
    L=len(z)-1
    h=2*L-1
    q=np.roll(p,-1,axis=0)
    faces=np.stack([p[:,:-1],q[:,:-1],q[:,1:],p[:,1:]],axis=2)
    i=np.arange(M)[:,None]*h+np.arange(L)+1
    f=np.stack([-i,np.roll(i,-1,axis=0),-(i+L-1),i+L],axis=2).astype(np.int32)
    f[:,0,2]=0
    f[:,-1,3]=0
    return faces,f

def profile(n,compact=False):
    """n intervals along the root, with separate integer counts elsewhere."""
    dx=.1524/n
    def seg(x,y):
        return np.linspace(x,y,max(1,round((y-x)/dx))+1)[:-1]
    disk=seg(0,.1016*2/3)
    tail=seg(0,.0508)
    if compact:
        z=np.r_[tail,np.linspace(.0508,.2032,n+1)[:-1],seg(.2032,.254),.254,.254]
        r=skin(z)
    else:
        z=np.r_[tail,np.linspace(.0508,.2032,n+1)[:-1],seg(.2032,.254),
                seg(.254,1.8288),seg(1.8288,2.4384),2.4384]
        r=skin(z)
    r[-1]=0
    return np.stack([np.r_[disk,r],np.r_[disk*0,z]],axis=1),len(disk)+len(tail)

def edges(q):
    for i,j in [(0,3),(1,2),(0,1),(3,2)]:
        yield tuple(sorted((tuple(q[i].round(11)),tuple(q[j].round(11)))))

def connect(surface,wall):
    """Give one flux to each new edge. Edge signs belong to the panels."""
    records=defaultdict(list)
    p=np.array(surface)
    for i,q in enumerate(p):
        for j,e in enumerate(edges(q)):
            assert e[0]!=e[1]
            records[e].append((i,j))
    extra=[]
    for q in wall:
        for j,e in enumerate(edges(q)):
            if e in records:
                assert len(records[e])==1
                records[e].append((len(p)+len(extra),j))
                extra.append(q)
    p=np.concatenate([p,extra])
    index=np.zeros((len(p),4),np.int32)
    for k,pair in enumerate(records.values(),1):
        assert len(pair)==2
        index[pair[0]]=k
        index[pair[1]]=-k
    return p,index,len(records),len(extra)

def make(n,M=96,swept=False,compact=False,radial=0):
    """Build one arm and its interface traces, then check all four openings."""
    assert M%96==0
    m=M//96
    angle,span,ta,tb,shift,thick=(19.,.022,.003,.027,.00125,.004) if swept else (12.,.018,.004,.022,0.,.005)
    factor=.1016/.024
    span,ta,tb,shift=np.array([span,ta,tb,shift])*factor
    line,lo=profile(n,compact)
    shell,index=strip(line,M,angle-1.875)
    hi=lo+n
    v=np.linspace(0.,1.,n+1)
    s=np.linspace(-.5,.5,m+1)
    root_r=skin(.0508+.1524*v)
    ang=np.deg2rad(angle+s*3.75)
    root=np.stack([np.cos(ang[:,None])*root_r,np.sin(ang[:,None])*root_r,
                    np.broadcast_to(.0508+.1524*v,(m+1,n+1))],axis=2)
    a=np.deg2rad(angle)
    u=np.array([np.cos(a),np.sin(a),0])
    t=np.array([-np.sin(a),np.cos(a),0])
    end=u*(skin(.127)*np.cos(np.pi/96)+span)+(shift+thick*s[:,None,None])*t+(ta+(tb-ta)*v[:,None])*np.array([0,0,1])
    nr=radial or max(2,round(n*span/.1524))
    arm=root+(end-root)*np.linspace(0.,1.,nr+1)[:,None,None,None]
    def quad(x):
        return np.stack([x[:-1,:-1],x[1:,:-1],x[1:,1:],x[:-1,1:]],axis=2).reshape(-1,4,3)
    parts=[quad(arm[:,0]),quad(arm[:,-1]),quad(arm[:,:,0]),quad(arm[:,:,-1]),quad(arm[-1])]
    # Only panels neighboring the hole have a new function on the wall.
    neighbors=np.concatenate([shell[-1,lo:hi],shell[m,lo:hi],shell[:m,lo-1],shell[:m,hi]])
    fin,ie,K,roots=connect(np.concatenate(parts),neighbors)
    assert roots==2*(m+n) and len(neighbors)==roots
    touched=np.unique(np.abs(index[:m,lo:hi]))-1
    assert min(touched)>=0 and len(touched)==2*n*m+n+m
    N=M*(2*(len(line)-1)-1)
    assert len(np.unique(np.concatenate([touched+j*N//4 for j in range(4)])))==4*len(touched)
    panels=M*(len(line)-1)+4*(len(fin)-roots-m*n)
    unknowns=N+4*(K-len(touched))
    assert unknowns==2*panels-M
    return shell,index,fin,ie,touched,dict(unknowns=unknowns,panels=panels,root_edges=4*roots,
        M=M,intervals=len(line)-1,n=n,span_cells=nr,fin_panels_per_arm=len(fin)-roots,
        max_step_mm=1000*np.linalg.norm(np.diff(line,axis=0),axis=1).max())
