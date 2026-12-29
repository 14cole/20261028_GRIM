"""bod.py: bodies of several solids (meters, axis z, nose up) and a truth of my own: raster of all solids, flood fill from outside.
argv[1] is the checkout."""
import sys, math, time, warnings, tempfile, pathlib
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
warnings.simplefilter('ignore')
from GRIM_Backend.po.calculation import round_body as rb
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape, estimate_body_from_mesh
TREE=pathlib.Path(sys.argv[1]).name
def rows(line,step):
    """profile with points no farther apart than step along slanted and straight parts (flat faces stay one piece)"""
    line=np.asarray(line,float); out=[line[0]]
    for p,q in zip(line[:-1],line[1:]):
        m=1 if step is None or abs(p[1]-q[1])<1e-12 else max(1,int(math.ceil(np.linalg.norm(q-p)/step)))
        out+=[p+(q-p)*(i+1)/m for i in range(m)]
    return np.array(out)
def rev(line,n=36,a=0.,step=.05,fins=()):
    """solid of revolution: line from axis to axis or a closed loop. fins: (side, row, height, sweep) grow out of facets of the mesh, one solid with it"""
    line=rows(line,step); turn=2*np.pi*(np.arange(n)+a/360*n)/n
    at=np.stack([line[:,None,0]*np.cos(turn),line[:,None,0]*np.sin(turn),np.repeat(line[:,1:],n,1)],-1); t=[]; gone={(k%n,j):(h,s) for k,j,h,s in fins}
    a0,b0,c0,d0=at[:-1],np.roll(at,-1,1)[:-1],at[1:],np.roll(at,-1,1)[1:]
    keep=np.ones(a0.shape[:2],bool)
    for (k,j),(h,s) in gone.items(): keep[j,k]=False
    out=[np.stack([a0,c0,d0],2)[keep],np.stack([a0,d0,b0],2)[keep]]
    for (k,j),(h,s) in gone.items():
        q=[a0[j,k],c0[j,k],d0[j,k],b0[j,k]]; mid=turn[k]+math.pi/n; w=np.array([math.cos(mid),math.sin(mid),0]); p=[x+h*w+np.array([0,0,s]) for x in q]
        out.append(np.array([[p[0],p[1],p[2]],[p[0],p[2],p[3]]]+[f for i in range(4) for f in ([q[i],q[(i+1)%4],p[(i+1)%4]],[q[i],p[(i+1)%4],p[i]])]))
    t=np.concatenate(out); area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1); t=t[area>1e-14]
    return t if np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()>0 else t[:,::-1]
def turned_z(t,deg): c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg)); return t@np.array([[c,-s,0],[s,c,0],[0,0,1.]]).T
def prism(poly,y0,y1,deg=0.):
    """flat plate: polygon in (radius, z), between y0 and y1, turned around the axis"""
    p=np.asarray(poly,float); m=len(p); lo,hi=(np.c_[p[:,0],np.full(m,y),p[:,1]] for y in (y0,y1)); t=[]
    for i in range(1,m-1): t+=[(lo[0],lo[i],lo[i+1]),(hi[0],hi[i+1],hi[i])]
    for i in range(m): j=(i+1)%m; t+=[(lo[i],hi[i],hi[j]),(lo[i],hi[j],lo[j])]
    t=np.array(t); t=t if np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()>0 else t[:,::-1]
    return turned_z(t,deg)
def fin(R,deg,z0=0.,root=.25,span=.12,thick=.006,tip=.1,sweep=0.,inside=.02): return prism([(R-inside,z0),(R+span,z0+sweep),(R+span,z0+sweep+tip),(R-inside,z0+root)],-thick/2,thick/2,deg)
def saddle(R,t,low,high,cover,deg=0.,n=36):
    """part of a sleeve that covers `cover` degrees"""
    m=max(2,int(round(n*cover/360))); turn=np.radians(deg+np.linspace(0,cover,m+1)); P=np.array([[R,low],[R+t,low],[R+t,high],[R,high]]); at=np.stack([P[:,None,0]*np.cos(turn),P[:,None,0]*np.sin(turn),np.repeat(P[:,1:],m+1,1)],-1); T=[]
    for i in range(4):
        j=(i+1)%4
        for k in range(m): T+=[(at[i,k],at[i,k+1],at[j,k+1]),(at[i,k],at[j,k+1],at[j,k])]
    for k,o in ((0,1),(m,-1)): q=[at[i,k] for i in range(4)][::o]; T+=[(q[0],q[1],q[2]),(q[0],q[2],q[3])]
    T=np.array(T); return T if np.einsum('ij,ij->i',T[:,0],np.cross(T[:,1],T[:,2])).sum()>0 else T[:,::-1]
def ogive(L,R,length,steps=12):
    rho=(R*R+length*length)/(2*R); z=np.linspace(0,length,steps+1); return [(0. if i==0 else max(0.,math.sqrt(max(rho*rho-(length-x)**2,0))-(rho-R)),L-x) for i,x in enumerate(z)]
def tube(r0,r1,low,high): return [(r1,high),(r1,low),(r0,low),(r0,high),(r1,high)]
# ---- truth
def closed(line): p=np.asarray(line,float); return p if np.allclose(p[0],p[-1]) else np.r_[p,p[:1]]
def fill(line,step):
    line=np.asarray(line,float); return np.concatenate([p+(q-p)*np.linspace(0,1,2+int(np.linalg.norm(q-p)/step))[:,None] for p,q in zip(line[:-1],line[1:])])
def inside(poly,X):
    p=closed(poly); (r1,h1),(r2,h2)=p[:-1].T,p[1:].T; out=np.zeros(len(X),bool)
    for some in np.array_split(np.arange(len(X)),max(1,len(X)//20000)):
        r,h=X[some,:1],X[some,1:]; c=(h1>h)!=(h2>h); at=r1+(h-h1)/np.where(h1==h2,1.,h2-h1)*(r2-r1); out[some]=(c&(at>r)).sum(1)%2==1
    return out
class Truth:
    """region that the radar can't get into: all solids, gaps under 0.2% of the length closed"""
    def __init__(s,lines,L=None,cell=6e-4,grow=1e-3):
        P=np.concatenate([np.asarray(l,float) for l in lines]); s.L=L or np.ptp(P[:,1]); s.h=cell*s.L; s.g=grow*s.L; pad=12*s.h
        s.r=np.arange(0,P[:,0].max()+pad,s.h)+s.h/2; s.z=np.arange(P[:,1].min()-pad,P[:,1].max()+pad,s.h)+s.h/2; Z,Rr=np.meshgrid(s.z,s.r,indexing='ij'); s.X=np.c_[Rr.ravel(),Z.ravel()]; s.shape=Z.shape
        m=np.zeros(len(s.X),bool)
        for l in lines: m|=s.mask(l)
        s.outside=s.flood(m)
    def mask(s,l): return inside(l,s.X)|(cKDTree(fill(l,s.h/2)).query(s.X,distance_upper_bound=s.g)[0]<=s.g)
    def flood(s,m):
        free=~m.reshape(s.shape); lab,_=ndimage.label(free); edge=np.unique(np.r_[lab[0],lab[-1],lab[:,-1]]); return np.isin(lab,edge[edge>0])
    def off(s,line,open_=3):
        """largest place that is in one of the two regions only, as (thickness-filtered) surface of its cut over that of the body, and where"""
        mine=~s.flood(s.mask(line)); d=mine^(~s.outside); d=ndimage.binary_opening(d,np.ones((open_,open_)),border_value=0)
        if not d.any(): return 0.,None
        i,j=np.nonzero(d); big=(mine&s.outside)[i,j].mean(); return d.sum()/(~s.outside).sum(),(s.r[j].min(),s.r[j].max(),s.z[i].min(),s.z[i].max(),'too much' if big>.5 else 'missing')
    def seen(s,X):
        i=np.clip(np.round((X[:,1]-s.z[0])/s.h).astype(int),0,len(s.z)-1); j=np.clip(np.round((X[:,0]-s.r[0])/s.h).astype(int),0,len(s.r)-1); return s.outside[i,j]
def outline_of(b): o=b.outline.copy(); return o
def rz(b,T):
    x=T-b.foot; h=x@b.axis; return np.stack([np.linalg.norm(x-h[...,None]*b.axis,axis=-1),h],-1)
def crossings(o):
    p,q=o[:-1],o[1:]; d=q-p; n=len(p); cr=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]; u=d/np.maximum(np.linalg.norm(d,axis=1),1e-300)[:,None]
    back=int((np.einsum('ij,ij->i',u[:-1],u[1:])<-.9999).sum()); i,j=np.triu_indices(n,2); a=cr(d[i],p[j]-p[i]); b=cr(d[i],q[j]-p[i]); c=cr(d[j],p[i]-p[j]); e=cr(d[j],q[i]-p[j]); return back,int(((a*b<-1e-18)&(c*e<-1e-18)).sum())
def look(parts,skins=None):
    """parts: [(kind, triangles, profile or None)], kind 'body' (belongs into the outline), 'fin' (must not), 'left' (round, stays with the estimate), 'in' (hidden)"""
    T=np.concatenate([p[1] for p in parts]); tag=np.repeat([p[0] for p in parts],[len(p[1]) for p in parts]); num=np.repeat(np.arange(len(parts)),[len(p[1]) for p in parts])
    return T,tag,num
def judge(name,parts,skin=None,say=True,move=None):
    T,tag,num=look(parts); lines=[p[2] for p in parts if p[0] in ('body','in') and p[2] is not None]; tr=Truth(lines); t0=time.time(); X=T if move is None else T@move[0].T+move[1]
    try: s=MeshShape(np.asarray(X,np.float32).astype(float),skin=skin); b=rb.find_round_body(s.triangles,s.skin)
    except rb.PartsApart as e: r=dict(name=name,said='REFUSED '+e.told('m')[37:]); 
    except Exception as e: r=dict(name=name,said=type(e).__name__+' '+str(e)[:90])
    else:
        if b is None: r=dict(name=name,said='no round body')
        else:
            o=b.outline.copy(); 
            if move is not None:      # back into the frame of the parts: the foot of the axis and its direction
                ax=b.axis@move[0]; o[:,1]=(ax[2])*(o[:,1]+(b.foot@b.axis)-(move[1]@b.axis)); 
            o=o if o[0,1]>o[-1,1] else o[::-1]; off,where=tr.off(o); r=dict(name=name,b=b,o=o,off=off,where=where,cross=crossings(o/tr.L),tr=tr)
            A=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2; N=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])/np.maximum(2*A,1e-300)[:,None]; c=T.mean(1)+N*2.6e-3*tr.L; seen=tr.seen(np.c_[np.hypot(c[:,0],c[:,1]),c[:,2]])
            d=np.zeros(len(T),bool); drawn=getattr(b,'drawn',np.zeros(0,int)); many=len(drawn)>0
            if many and len(s.triangles)==len(T): d[drawn]=True
            elif many: d[cKDTree(T.mean(1) if move is None else X.mean(1)).query(s.triangles[drawn].mean(1))[1]]=True
            r.update(many=many,shown=b.shown,mixed=b.mixed,twice=A[seen&(tag=='body')&~d].sum()/max(A[seen&(tag=='body')].sum(),1e-9) if many else 0.,lost=A[seen&np.isin(tag,('fin','left'))&d].sum()/max(A[seen&np.isin(tag,('fin','left'))].sum(),1e-9),d=d,seen=seen,tag=tag)
    r['t']=time.time()-t0
    if say: told(r)
    return r
def told(r):
    if 'said' in r: print(f"{r['name']:66s} {r['said']}  ({r['t']:.1f} s)",flush=True); return
    w=r['where']; o=r['o']; bad='WRONG ' if r['off']>.002 or sum(r['cross']) or r['twice']>.01 or r['lost']>.01 else 'right '
    print(f"{r['name']:66s} {bad} outline {100*r['off']:.2f}% off"+(f" ({w[4]}: r {1e3*w[0]:.0f}-{1e3*w[1]:.0f}, z {1e3*w[2]:.0f}-{1e3*w[3]:.0f} mm)" if w else '')+f", {len(o)} points, turns back/crosses {r['cross'][0]}/{r['cross'][1]}, shown {r['shown']:.2f}, mixed {r['mixed']:.2f}, {'own triangles' if r['many'] else 'mesh_of'}, counted twice {100*r['twice']:.1f}%, lost {100*r['lost']:.1f}% ({r['t']:.1f} s)",flush=True)
