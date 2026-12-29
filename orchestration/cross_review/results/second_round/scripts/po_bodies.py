"""Realistic bodies: finned rockets and an aircraft with a duct, regular or irregular triangles."""
import numpy as np, math
from po_lib import *

def ogive_line(L=2.4, R=0.1, nose=0.5, n=14, tail="flat", k=1):
    """(radius, height) from the nose (height L) to the tail (height 0)."""
    rho=(R*R+nose*nose)/(2*R)
    x=np.linspace(0,1,n+1)
    z=nose*x; r=np.sqrt(np.maximum(rho**2-(nose-z)**2,0))-(rho-R); r[0]=0; r[-1]=R
    line=[(a,L-b) for a,b in zip(r,z)]
    if tail=="boat": line+=[(R,0.2*L*0.5),(0.7*R,0.0),(0.0,0.0)]
    else: line+=[(R,0.0),(0.0,0.0)]
    return np.array(line)

def refine_line(line, step):
    out=[line[0]]
    for a,b in zip(line[:-1],line[1:]):
        m=max(1,int(math.ceil(np.linalg.norm(b-a)/step)))
        out+= [a+(b-a)*(i+1)/m for i in range(m)]
    return np.array(out)

def irregular(line, sides, rng, jitter=0.25):
    """The same surface, its points moved along the surface at random (staying on the curve of the outline)."""
    from scipy.spatial import Delaunay
    line=np.asarray(line,float); seg=np.linalg.norm(np.diff(line,axis=0),axis=1); s=np.concatenate([[0],np.cumsum(seg)])
    # rings at the points of the outline; between rings triangles with staggered corners; corners of the outline stay
    turn=2*math.pi/sides; rings=[]
    corner=np.zeros(len(line),bool); corner[0]=corner[-1]=True
    for i in range(1,len(line)-1):
        a,b=line[i]-line[i-1],line[i+1]-line[i]
        corner[i]=np.dot(a,b)/np.linalg.norm(a)/np.linalg.norm(b)<math.cos(math.radians(12))
    for i,(r,z) in enumerate(line):
        if r==0: rings.append(np.array([[0,0,z]])); continue
        t=turn*(np.arange(sides)+0.5*(i%2)+rng.uniform(-jitter,jitter,sides))
        if corner[i]: R_=np.full(sides,r); Z=np.full(sides,z)
        else:
            d=rng.uniform(-jitter,jitter,sides)
            at=s[i]+np.where(d<0,d*(s[i]-s[i-1]),d*(s[i+1]-s[i]))
            R_=np.interp(at,s,line[:,0]); Z=np.interp(at,s,line[:,1])
        rings.append(np.stack([R_*np.cos(t),R_*np.sin(t),Z],1))
    tri=[]
    for i in range(len(rings)-1):
        a,b=rings[i],rings[i+1]
        if len(a)==1:
            for j in range(len(b)): tri.append([a[0],b[j],b[(j+1)%len(b)]])
        elif len(b)==1:
            for j in range(len(a)): tri.append([a[j],b[0],a[(j+1)%len(a)]])
        else:
            n=len(a); up=i%2==0
            for j in range(n):
                k=(j+1)%n
                if up: tri+= [[a[j],b[j],a[k]],[a[k],b[j],b[k]]]
                else: tri+= [[a[j],b[j],b[k]],[a[j],b[k],a[k]]]
    return np.array(tri,float)

def fin(R=0.1, root=0.35, tip=0.2, span=0.18, thick=0.006, z0=0.05, sweep=0.15, bury=0.02, n=3):
    """A flat fin in the plane y=0 from the skin outward along x; closed solid, root buried in the body."""
    h=thick/2
    P=[(R-bury,z0),(R-bury,z0+root),(R+span,z0+root-sweep),(R+span,z0+root-sweep-tip)]
    A=[(x,-h,z) for x,z in P]; B=[(x,h,z) for x,z in P]
    q=[quad(A[0],A[3],A[2],A[1],n,n), quad(B[0],B[1],B[2],B[3],n,n)]
    for i in range(4):
        j=(i+1)%4; q.append(quad(A[i],A[j],B[j],B[i],n,1))
    t=np.concatenate(q)
    v=np.einsum("ij,ij->",t[:,0],np.cross(t[:,1],t[:,2]))/6
    return t if v>0 else t[:,::-1]

def rocket(sides=36, irregular_seed=None, fins=4, tail="flat", L=2.4, R=0.1, nose=0.5, step=0.06, n=14, turn=0.0, thick=0.006):
    line=refine_line(ogive_line(L,R,nose,n,tail),step)
    if irregular_seed is None: body=revolve(line,sides,turn)
    else: body=irregular(line,sides,np.random.default_rng(irregular_seed))
    parts=[body]
    for i in range(fins): parts.append(fin(R,thick=thick)@rot((0,0,1),360*i/max(fins,1)).T)
    return np.concatenate(parts), line, len(body)

def volume(t): return np.einsum("ij,ij->",t[:,0],np.cross(t[:,1],t[:,2]))/6
