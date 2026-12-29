"""A second 3-D PEC vehicle family with thin, finite solid fins. Lengths in meters."""
from itertools import product
import numpy as np
from solid import _wind, subdivide, check, size, FINS

N=8
R=.085
T=.010
X=np.array([-.96,-.87,-.78,-.69,-.60,-.45,-.30,-.15,-.06,.03,.12,.21,.34,.47,.60])
# start/stop root station, projected span, tip x limits, radial intervals
PLAN={
    'straight':(1,4,.14,-.87,-.60,2),
    'swept':(1,4,.14,-.93,-.72,2),
    'delta':(1,4,.14,-.83,-.83,3),
    'wing':(7,11,.24,-.24,-.06,4),
}

def attachments(fin,enabled=None):
    if fin not in FINS:raise ValueError('unknown fin')
    if fin=='none':return []
    selected=[('swept' if fin=='wing' else fin,j) for j in (0,3,6,9)]
    if fin=='wing':selected.extend([('wing',0),('wing',6)])
    if enabled is None:return selected
    chosen=set(enabled)
    return [t for t in selected if t in chosen]

def mesh(fin='none',level=0,enabled=None):
    """Outward-oriented indexed triangle geometry in meters.

    enabled takes the same tuples as solid.mesh. External numbers remain 0/3/6/9
    for the four cardinal faces even though the body here is an octagon.
    """
    V=[];F=[]
    def pt(v):
        V.append(np.asarray(v,dtype=float));return len(V)-1
    def quad(a,b,c,d):
        if np.sum((V[a]-V[c])**2)<=np.sum((V[b]-V[d])**2)+1e-14:
            F.extend(((a,b,c),(a,c,d)))
        else:F.extend(((a,b,d),(b,c,d)))
    a=(np.arange(N)-.5)*2*np.pi/N
    corners=np.c_[np.cos(a),np.sin(a)]
    def ring(x,r):
        return [pt((x,r*c,r*s)) for c,s in corners]
    def fan(path,center):
        for i,p in enumerate(path):F.append((path[i-1],p,center))
    shell=[ring(x,R) for x in X]
    installed=attachments(fin,enabled)
    strip={};occupied=set()
    for tag,j in installed:
        a,b=PLAN[tag][:2]
        for i in range(a,b):occupied.add((i,j))
    # Refine cardinal strips only at the fin and wing footprints. The body
    # away from these strips has identical vertices and faces in all variants.
    for tag,j in attachments('wing'):
        a,b=PLAN[tag][:2];k=2*(j//3)
        edge=corners[k+1]-corners[k]
        tangent=edge/size(edge)
        mid=R*(corners[k]+corners[k+1])/2
        for i in range(a,b+1):
            strip[i,j]=[pt([X[i],*(mid+h*tangent)]) for h in (-T/2,T/2)]
    for i,(A,B) in enumerate(zip(shell,shell[1:])):
        for k in range(N):
            n=(k+1)%N
            j=3*(k//2) if not k%2 else -1
            p=[A[k],*strip.get((i,j),[]),A[n]]
            q=[B[k],*strip.get((i+1,j),[]),B[n]]
            if len(p)!=len(q):
                c=pt(.25*(V[A[k]]+V[A[n]]+V[B[k]]+V[B[n]]))
                fan(p+q[::-1],c)
            else:
                for r in range(len(p)-1):
                    if r==1 and (i,j) in occupied:continue
                    quad(p[r],p[r+1],q[r+1],q[r])
    fan(shell[0],pt((-.96,0.,0.)))
    base=shell[-1]
    for i in (1,2):
        tip=ring(.60+i*.12,R*(3-i)/3)
        for j in range(N):quad(base[j-1],base[j],tip[j],tip[j-1])
        base=tip
    fan(base,pt((.96,0.,0.)))
    for tag,j in installed:
        a,b,H,x0,x1,m=PLAN[tag]
        normal=np.array([[1.,0.],[0.,1.],[-1.,0.],[0.,-1.]])[j//3]
        old=[[strip[i,j][side] for i in range(a,b+1)] for side in (0,1)]
        for t in range(1,m+1):
            u=t/m;n=(m-t if tag=='delta' else b-a)+1
            xs=np.linspace((1-u)*X[a]+u*x0,(1-u)*X[b]+u*x1,n)
            new=[[pt((x,*(V[strip[a,j][s]][1:]+u*H*normal))) for x in xs] for s in (0,1)]
            for p,q in zip(old,new):
                for h in range(n-1):quad(p[h],p[h+1],q[h+1],q[h])
                if len(p)>len(q):F.append((p[-2],p[-1],q[-1]))
            for k in (0,-1):quad(old[0][k],old[1][k],new[1][k],new[0][k])
            old=new
        for h in range(len(old[0])-1):quad(old[0][h],old[1][h],old[1][h+1],old[0][h+1])
    v,f=np.asarray(V),_wind(F)
    if level<0 or level%1 not in (0,.5):raise ValueError('level must be a nonnegative half integer')
    for _ in range(int(level)):v,f=subdivide(v,f)
    if level%1:v,f=subdivide(v,f,.092/2**int(level))
    return v,f

def analytic(fin,enabled=None):
    A=N*R**2*np.sin(2*np.pi/N)/2
    P=2*N*R*np.sin(np.pi/N)
    volume=A*(1.56+.36/3)
    area=A+P*(1.56+.5*np.hypot(.36,R*np.cos(np.pi/N)))
    for tag,j in attachments(fin,enabled):
        a,b,H,x0,x1,_=PLAN[tag]
        root=X[b]-X[a]
        side=.5*(root+x1-x0)*H
        volume+=T*side
        area+=2*side+T*(np.hypot(H,x1-X[b])+np.hypot(H,x0-X[a])+x1-x0-root)
    return volume,area

def verify(fin,level=0,enabled=None):
    v,f=mesh(fin,level,enabled)
    nv,nf,vol,emin,emax,S=check(v,f)
    dv,ds=np.abs(np.array(analytic(fin,enabled))-[vol,S])
    assert dv<1e-13 and ds<1e-12
    p=v[f]
    x=p-np.roll(p,1,axis=1);y=p-np.roll(p,-1,axis=1)
    angles=np.rad2deg(np.arccos(np.sum(x*y,axis=2)/size(x)/size(y)))
    return nf,emin,emax,angles.min(),dv,ds

if __name__=='__main__':
    for level in (0,.5,1,1.5):
        for fin in FINS:print(level,fin,*verify(fin,level),flush=True)
    for fin in FINS[1:]:
        choices=attachments(fin)
        for bits in product((0,1),repeat=len(choices)):
            verify(fin,enabled={a for a,b in zip(choices,bits) if b})
    print('All geometry checks passed')
