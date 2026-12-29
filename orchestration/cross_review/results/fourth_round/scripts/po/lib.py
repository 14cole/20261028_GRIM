"""Common functions. argv[1] = tree. OLD is the new tree without its new rule (checked once against v234)."""
import math, os, sys, tempfile, warnings, time
from pathlib import Path
for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS'): os.environ.setdefault(n,'1')
warnings.simplefilter('ignore')
R=Path(__file__).resolve().parents[5]/'reviews'
T=Path(sys.argv[1]).resolve(); sys.path[:0]=[str(T/'tools/GHOST'),str(T)]
import numpy as np
def load(path):
    text=Path(path).read_text(encoding='utf-8').split("\nif __name__ == '__main__':")[0]
    space={'__file__':str(path),'__name__':'base'}; exec(compile(text,str(path),'exec'),space); return space
W=load(R/'PO_rim/unswept_wing.py')
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
try:
    from GRIM_Backend.po.calculation import small_roundings as SR
    JOINED=SR.Roundings.joined
except ImportError: SR=None
INCH=.0254; WAVE=11.80285*INCH   # m at 1 GHz
def none(self,wavelengths,cancel_check=None):
    n=len(np.atleast_1d(wavelengths)); e=np.zeros((0,3))
    many=n; w=np.atleast_1d(np.asarray(wavelengths,float))
    if 'rung' in (SR.JoinedEdges.__doc__ or ''):        # since commit eb3249f0 a fourth value tells how much each of a few wavelengths counts
        step=np.log(w)/math.log(SR._APART); low=np.floor(step+1e-9); part=np.clip(step-low,0.,1.); rungs=np.unique(np.concatenate([low,low[part>0.]+1.])); many=len(rungs)
        shares=(rungs[:,None]==low)*(1.-part)+(rungs[:,None]==low+1.)*part
    out=SR.JoinedEdges(e,e,np.zeros(0),np.zeros((0,2,3)),np.zeros((0,2)),np.zeros((0,2)),np.zeros(0),np.zeros((0,2),int),np.zeros((0,many)),np.zeros((0,2),bool)),np.ones((len(self.turn),many))
    if hasattr(SR,'LowSteps'): out+=(SR.LowSteps(np.zeros(0),np.zeros((0,many))),)        # a third value since commit 031fcb98
    return out+(shares,) if 'rung' in (SR.JoinedEdges.__doc__ or '') else out
def field(tri,looks,ghz,rule=True,impedance=None,**k):
    body=tri if isinstance(tri,MeshBody) else MeshBody(MeshShape(tri,**k),bounces=1)
    if SR: SR.Roundings.joined=JOINED if rule else none
    try: return body.fields(np.asarray(looks,float),np.atleast_1d(ghz),workers=1,impedance=impedance)
    finally:
        if SR: SR.Roundings.joined=JOINED
def db(f,span=1.): return 20*np.log10(np.maximum(np.abs(f),1e-9)/span)+10*math.log10(4*math.pi)
def orient(p):
    """closed outline, clockwise as fin_section, inches"""
    p=np.asarray(p,float); p=p[np.append(True,np.linalg.norm(np.diff(p,axis=0),axis=1)>1e-6)]
    if np.linalg.norm(p[0]-p[-1])>1e-9: p=np.r_[p,p[:1]]
    a=0.5*np.sum(p[:-1,0]*p[1:,1]-p[1:,0]*p[:-1,1])
    return p if a<0 else p[::-1]
def looks2(ang):
    a=np.radians(ang); return np.stack([np.cos(a),0*a,np.sin(a)],1)
def extruded(p,span=2.):
    """strips and end caps by ear clipping free Delaunay fan: caps from scipy triangulation of the polygon"""
    q=p[:-1]*INCH; n=len(q); out=[]
    near,far=(np.stack([q[:,0],np.full(n,y),q[:,1]],1) for y in (-span/2,span/2))
    for i in range(n):
        j=(i+1)%n; out+=[(near[i],near[j],far[j]),(near[i],far[j],far[i])]
    for a,b,c in ears(q): out+=[(near[c],near[b],near[a]),(far[a],far[b],far[c])]
    out=np.array(out); 
    vol=np.einsum('ij,ij->i',out[:,0],np.cross(out[:,1],out[:,2])).sum()
    return out if vol>0 else out[:,::-1]
def ears(q):
    idx=list(range(len(q))); area=0.5*np.sum(q[:,0]*np.roll(q[:,1],-1)-np.roll(q[:,0],-1)*q[:,1]); s=1 if area>0 else -1; out=[]
    cr=lambda a,b,c:s*((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
    while len(idx)>3:
        best=None
        for k in range(len(idx)):
            i,j,l=idx[k-1],idx[k],idx[(k+1)%len(idx)]
            if cr(q[i],q[j],q[l])<=1e-18: continue
            if any(cr(q[i],q[j],q[m])>=-1e-18 and cr(q[j],q[l],q[m])>=-1e-18 and cr(q[l],q[i],q[m])>=-1e-18 for m in idx if m not in (i,j,l)): continue
            best=k; break
        if best is None: best=min(range(len(idx)),key=lambda k:abs(cr(q[idx[k-1]],q[idx[k]],q[idx[(k+1)%len(idx)]])))
        out.append((idx[best-1],idx[best],idx[(best+1)%len(idx)])); idx.pop(best)
    return out+[tuple(idx)]
def exact2(p,ghz,ang):
    W['ANGLES']=list(map(float,ang)); v,h=W['exact'](p,ghz); return np.stack([v,h],1)
def told(off,some): 
    o=off[some]; return f'{o.mean():+5.1f} max{np.abs(o).max():5.1f} {100*np.mean(np.abs(o)<=3):3.0f}%' if some.any() else '   -'
def compare2(name,p,ghzs,ang,below=20.,exact_p=None,show=False,quiet=False):
    p=orient(p); body=MeshBody(MeshShape(extruded(p)),bounces=1); L=looks2(ang); out={}
    for g in ghzs:
        ex=exact2(orient(exact_p) if exact_p is not None else p,g,ang); o,n=(db(field(body,L,g,r)[:,0,:2],2.) for r in (False,True))
        out[g]=(ex,o,n)
        if quiet: continue
        s=[]
        for k,pol in ((1,'HH'),(0,'VV')):
            some=ex[:,k]>ex[:,k].max()-below
            bad=some&(np.abs(o[:,k]-ex[:,k])<=3)&(np.abs(n[:,k]-ex[:,k])>3); good=some&(np.abs(o[:,k]-ex[:,k])>3)&(np.abs(n[:,k]-ex[:,k])<=3)
            s.append(f'{pol} old {told(o[:,k]-ex[:,k],some)} new {told(n[:,k]-ex[:,k],some)} | right->wrong {bad.sum():3d} wrong->right {good.sum():3d} of {some.sum():3d}')
        print(f'{name:34s} {g:5.2f} GHz '+' || '.join(s),flush=True)
    return out

def load_rims():
    path=R/'PO_rim/irregular_rims.py'; text=path.read_text().split("\nif __name__ == '__main__':")[0]
    text=text.replace("while s < along[-1] - .5 * side:","while s < along[-1] - .5 * side or not places:")   # a fillet's steps are shorter than a triangle
    space={'__file__':str(path),'__name__':'base'}; exec(compile(text,str(path),'exec'),space); return space
RIMS=load_rims()
def ogive(radius,length,count=60): return RIMS['ogive'](radius,length,count)
def turned(line,sides=72):
    around,out=2*np.pi*np.arange(sides+1)/sides,[]
    ring=lambda r,z: np.stack([r*np.cos(around),r*np.sin(around),np.full(sides+1,z)],1)
    for (r,z),(s,w) in zip(line,line[1:]):
        a,b=ring(r,z),ring(s,w)
        for i in range(sides):
            if s>0: out.append((a[i],b[i],b[i+1]))
            if r>0: out.append((a[i],b[i+1],a[i+1]))
    out=np.array(out)*INCH
    vol=np.einsum('ij,ij->i',out[:,0],np.cross(out[:,1],out[:,2])).sum()
    return out if vol>0 else out[:,::-1]
def looks3(asp,az=.01):
    t=np.radians(asp); return np.stack([np.sin(t)*math.cos(az),np.sin(t)*math.sin(az),np.cos(t)],1)
def exact3(line,ghz,asp):
    RIMS['ASPECTS']=np.asarray(asp,float); return db(RIMS['exact'](line,ghz,None).T)     # look, (VV, HH)
def comparebor(name,line,ghzs,asp,sides=72,groups=((0,3),(3,10),(10,30),(30,90)),exact_line=None,tri=None):
    tri=turned(line,sides) if tri is None else tri; body=MeshBody(MeshShape(tri),bounces=1); L=looks3(asp); out={}
    for g in ghzs:
        ex=exact3(line if exact_line is None else exact_line,g,asp); o,n=(db(field(body,L,g,r)[:,0,:2]) for r in (False,True)); out[g]=(ex,o,n)
        for k,pol in ((1,'HH'),(0,'VV')):
            print(f'{name:30s} {g:5.2f} GHz {pol} '+' | '.join(f'{a}-{b}: exact {10*np.log10(np.mean(10**(ex[w,k]/10))):6.1f} old {np.mean(o[w,k]-ex[w,k]):+5.1f} ({np.mean(np.abs(o[w,k]-ex[w,k])<=3):4.0%}) new {np.mean(n[w,k]-ex[w,k]):+5.1f} ({np.mean(np.abs(n[w,k]-ex[w,k])<=3):4.0%})' for a,b in groups for w in [(asp>=a)&(asp<=b)] if w.any()),flush=True)
    return out
def arc(x,y,r,s,tot,n): v=np.radians(s+np.linspace(0,tot,n+1)); return np.c_[x+r*np.cos(v),y+r*np.sin(v)]
