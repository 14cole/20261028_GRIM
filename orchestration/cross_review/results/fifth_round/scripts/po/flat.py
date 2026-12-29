"""plates with rounded edges of any convex planform, radius linear over the planform: closed meshes in meters, z is the thickness"""
from shapes17 import *
from scipy.spatial import Delaunay
def rounded_poly(P,R,step_deg=10.):
    """convex polygon (CCW) with corner radii R (planform), points"""
    P=np.asarray(P,float); n=len(P); out=[]; R=np.broadcast_to(R,n)
    for i in range(n):
        p,q,r=P[i-1],P[i],P[(i+1)%n]
        if R[i]<=0: out.append(tuple(q)); continue
        a,b=(p-q)/np.linalg.norm(p-q),(r-q)/np.linalg.norm(r-q); half=math.acos(np.clip(a@b,-1,1))/2; c=q+(a+b)/np.linalg.norm(a+b)*R[i]/math.sin(half); s,e=q+a*R[i]/math.tan(half)-c,q+b*R[i]/math.tan(half)-c
        t=math.atan2(s[1],s[0]); d=math.atan2(s[0]*e[1]-s[1]*e[0],s@e); m=max(1,round(abs(math.degrees(d))/step_deg)); out+=[tuple(c+R[i]*np.array([math.cos(v),math.sin(v)])) for v in t+d*np.linspace(0,1,m+1)]
    return np.array(out)
def subdivide(P,side):
    out=[]
    for a,b in zip(P,np.roll(P,-1,axis=0)):
        m=max(1,round(np.linalg.norm(b-a)/side)); out+=[a+(b-a)*i/m for i in range(m)]
    return np.array(out)
def slab(P,r,n,side,inner=True,corner_deg=30.,seed=0,shake=0.,angles=None,caps=None):
    """P: planform polygon CCW (its points may be corners); r: radius, or (r0,gx,gy); n steps from top to bottom"""
    P=np.asarray(P,float); A=.5*np.sum(P[:,0]*np.roll(P[:,1],-1)-np.roll(P[:,0],-1)*P[:,1]); P=P if A>0 else P[::-1]
    rad=(lambda q: np.full(len(q),float(r))) if np.isscalar(r) else (lambda q: r[0]+q@np.array(r[1:]))
    Q=subdivide(P,side) if side else P.copy(); m=len(Q)
    # normals of the sides; corners get several directions
    d=np.roll(Q,-1,axis=0)-Q; d/=np.linalg.norm(d,axis=1)[:,None]; N=np.stack([d[:,1],-d[:,0]],1); base=[]; dirs=[]; idx=[]
    for i in range(m):
        a,b=N[i-1],N[i]; t=math.degrees(math.atan2(a[0]*b[1]-a[1]*b[0],a@b)); k=max(1,math.ceil(t/corner_deg-1e-9)) if t>1e-6 else 0
        for j in range(k+1):
            v=math.radians(t*j/k) if k else 0.; c,s=math.cos(v),math.sin(v); base.append(Q[i]); dirs.append((c*a[0]-s*a[1],s*a[0]+c*a[1])); idx.append(i)
    base,dirs=np.array(base),np.array(dirs); th=np.radians(np.linspace(90,-90,n+1)) if angles is None else np.radians(angles); R=rad(base)
    ring=[np.c_[base+(R*math.cos(t))[:,None]*dirs,R*math.sin(t)] if abs(math.cos(t))>1e-9 else np.c_[base,R*math.sin(t)] for t in th]
    out=[]; M=len(base)
    for u,v in zip(ring,ring[1:]):
        for i in range(M):
            j=(i+1)%M; quad=(u[i],v[i],v[j],u[j])
            for tri in ((quad[0],quad[1],quad[2]),(quad[0],quad[2],quad[3])) if (i%2 or not shake) else ((quad[0],quad[1],quad[3]),(quad[1],quad[2],quad[3])):
                if np.linalg.norm(np.cross(tri[1]-tri[0],tri[2]-tri[0]))>1e-12: out.append(tri)
    # flat faces; outline bulged a little for the triangulation
    c=Q.mean(0); S=Q+0.; along=np.linalg.norm(np.roll(Q,-1,axis=0)-Q,axis=1); 
    corner=[i for i in range(m) if abs(N[i-1][0]*N[i][1]-N[i-1][1]*N[i][0])>1e-9]
    for a,b in zip(corner,corner[1:]+[corner[0]+m]):
        for i in range(a+1,b):
            t=(i-a)/(b-a); S[i%m]=S[i%m]+N[a]*t*(1-t)*1e-3*np.linalg.norm(Q[b%m]-Q[a])
    I=np.zeros((0,2))
    if inner and side:
        lo,hi=Q.min(0),Q.max(0); gx=np.arange(lo[0],hi[0]+side,side); gy=np.arange(lo[1],hi[1]+side,side*.866); I=np.array([(x+(.5*side if k%2 else 0),y) for k,y in enumerate(gy) for x in gx]); 
        if shake: I=I+np.random.default_rng(seed).uniform(-shake,shake,I.shape)*side
        dist=np.min([(I-Q[i])@-N[i] for i in range(m)],axis=0); I=I[dist>.55*side]
    pts=np.r_[S,I]; D=Delaunay(pts).simplices; real=np.r_[Q,I]; rr=rad(real)
    a,b,cc=(real[D[:,i]] for i in range(3)); ar=(b[:,0]-a[:,0])*(cc[:,1]-a[:,1])-(b[:,1]-a[:,1])*(cc[:,0]-a[:,0]); D=np.where((ar<0)[:,None],D[:,::-1],D); D=D[np.abs(ar)>1e-12]
    s0=math.sin(th[0]); top=np.c_[real,rr*s0][D]; bot=np.c_[real,-rr*s0][D][:,::-1]
    out=np.concatenate([np.array(out),top,bot])*INCH
    vol=np.einsum('ij,ij->i',out[:,0],np.cross(out[:,1],out[:,2])).sum()
    return out if vol>0 else out[:,::-1]
def around(az,el=0.):
    a,e=np.radians(np.atleast_1d(az)),math.radians(el); return np.stack([np.cos(a)*math.cos(e),np.sin(a)*math.cos(e),np.full(len(a),math.sin(e))],1)
def closed(t):
    s=MeshShape(t); return s.open_part_count,s.part_count
