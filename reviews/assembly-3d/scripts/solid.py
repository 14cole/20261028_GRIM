"""Closed faceted PEC rocket test sections for a 3-D independent benchmark.
Run this file to check all 45 combinations at the selectable mesh densities.
Units are meters. Order of faces is deterministic. Outward winding.
"""
import numpy as np
from itertools import product

FINS=('none','straight','swept','delta','wing')
PORTS=('none','forward','near')
AFT=('flat','straight','taper')
N=12
angles=np.radians((np.arange(N)-.5)*360/N)
sc=np.stack([np.cos(angles),np.sin(angles)],axis=1)
X=np.arange(-8,6)*.12
R=.12
# The 'wing' option also includes a set of swept aft fins.
# indices of root section limits, projected span, tip aft/fore, radial divisions
PLAN={
 'straight':(1,4,.22,-.84,-.48,2),
 'swept':(1,4,.22,-.93,-.68,2),
 'delta':(1,4,.22,-.91,-.91,3),
 'wing':(7,11,.36,-.22,.04,3)
}

def size(v):
    return np.linalg.norm(v,axis=-1)

def _wind(faces):
    # Traverse shared edges and orient consistently from the first tube face.
    neigh=[[] for _ in faces]
    edge={}
    for i,(a,b,c) in enumerate(faces):
        for u,w in ((a,b),(b,c),(c,a)):
            key=(min(u,w),max(u,w))
            if key in edge:
                other,x=edge.pop(key)
                neigh[i].append((other,x==u))
                neigh[other].append((i,x==u))
            else:edge[key]=(i,u)
    assert not edge
    stack=[0]; flip={0:False}
    while stack:
        i=stack.pop()
        for j,reverse in neigh[i]:
            want=flip[i]^reverse
            if j in flip: assert flip[j]==want
            else:flip[j]=want;stack.append(j)
    assert len(flip)==len(faces)
    return np.asarray([f[::-1] if flip[i] else f for i,f in enumerate(faces)],dtype=np.int64)

def subdivide(V,F,threshold=0.):
    """Split all edges longer than threshold, with shared new vertices."""
    vertices=list(V)
    out=[]; ids={}
    def mid(a,b):
        key=min(a,b),max(a,b)
        if key not in ids:
            ids[key]=None
            if np.sum((V[a]-V[b])**2)>threshold**2:
                ids[key]=len(vertices);vertices.append(.5*(V[a]+V[b]))
        return ids[key]
    for a,b,c in F:
        d,e,f=mid(a,b),mid(b,c),mid(c,a)
        n=sum(t is not None for t in (d,e,f))
        if n==3:out.extend(((a,d,f),(d,b,e),(f,e,c),(d,e,f)))
        elif n==0:out.append((a,b,c))
        else:
            for _ in range(3):
                if d is not None and f is None:break
                a,b,c=b,c,a;d,e,f=e,f,d
            if n==1:out.extend(((a,d,c),(d,b,c)))
            else:
                out.append((d,b,e))
                if np.sum((vertices[a]-vertices[e])**2)<np.sum((vertices[d]-vertices[c])**2):
                    out.extend(((a,d,e),(a,e,c)))
                else:out.extend(((a,d,c),(d,e,c)))
    return np.asarray(vertices),np.asarray(out,dtype=np.int64)

def mesh(fin='none',inlet='none',exhaust='flat',level=0,enabled=None):
    """Generate a full vehicle, optionally retaining only the designated attachments.

    enabled is an iterable of (planform, face number) tuples. It filters the attachments
    in the requested vehicle. An empty set gives the body without projections.
    The wing configuration uses 'swept' for its four tail surfaces and 'wing' for
    its two midbody surfaces. Cardinal face numbers are 0 (+y), 3 (+z), 6 (-y), 9 (-z).
    """
    if fin not in FINS or inlet not in PORTS or exhaust not in AFT:raise ValueError('unknown test configuration')
    V=[];F=[]
    def point(v):
        V.append(np.asarray(v,dtype=float));return len(V)-1
    def ring(x,r):
        return [point([x,r*c,r*s]) for c,s in sc]
    def quad(a,b,c,d):
        if np.sum((V[a]-V[c])**2)<=np.sum((V[b]-V[d])**2)+1e-14:
            F.extend(((a,b,c),(a,c,d)))
        else:F.extend(((a,b,d),(b,c,d)))
    def band(L,U,skip=()):
        for j in range(N):
            if j not in skip:
                q=(j+1)%N;quad(L[j],L[q],U[q],U[j])
    def fan(L,x):
        p=point([x,0,0])
        for j in range(N):F.append((L[j],L[(j+1)%N],p))
    attachments=[]
    if fin!='none':
        attachments.extend([('swept' if fin=='wing' else fin,j) for j in range(0,N,3)])
        if fin=='wing':attachments.extend([('wing',0),('wing',6)])
    if enabled is not None:
        selected=set(enabled)
        attachments[:]=[item for item in attachments if item in selected]
    omitted=[set() for i in range(len(X)-1)]
    for tag,j in attachments:
        a,b,*_=PLAN[tag]
        for i in range(a,b):omitted[i].add(j)
    if inlet!='none':
        ix={'near':5,'forward':12}[inlet]
        assert 0 not in omitted[ix]
        omitted[ix].add(0)
    tube=[ring(x,R) for x in X]
    for i,skip in enumerate(omitted):band(tube[i],tube[i+1],skip)
    last=tube[-1]
    for x,r in ((.72,.08),(.84,.04)):
        tip=ring(x,r);band(last,tip);last=tip
    fan(last,.96)
    last=ring(-.96,.075);band(tube[0],last)
    if exhaust=='flat':fan(last,-.96)
    else:
        for i in [1,2]:
            cap=ring(-.96+i*.09,.075-(.015*i if exhaust=='taper' else 0.))
            band(last,cap);last=cap
        fan(last,-.78)
    if inlet!='none':
        lip=[tube[ix][0],tube[ix+1][0],tube[ix+1][1],tube[ix][1]]
        floor=[point(V[n]-[0.,.075,0.]) for n in lip]
        for j in range(4):quad(lip[j-1],lip[j],floor[j],floor[j-1])
        quad(*floor)
    for tag,j in attachments:
        a,b,span,low,high,m=PLAN[tag]
        normal=np.array([0.,np.cos(j*2*np.pi/N),np.sin(j*2*np.pi/N)])
        def row(t,n):
            if t==0:return [tube[i][j+n] for i in range(a,b+1)]
            u=t/m; start=(1-u)*X[a]+u*low;stop=(1-u)*X[b]+u*high
            count=(m-t if tag=='delta' else b-a)+1
            offset=V[tube[a][j+n]][1:]+span*u*normal[1:]
            return [point([x,*offset]) for x in np.linspace(start,stop,count)]
        for t in range(m+1):
            new=[row(t,n) for n in range(2)]
            if t:
                for r,s in zip(last,new):
                    for h in range(len(s)-1):quad(r[h],r[h+1],s[h+1],s[h])
                    if len(s)<len(r):F.append((r[-2],r[-1],s[-1]))
                for k in (0,-1):quad(last[0][k],last[1][k],new[1][k],new[0][k])
            last=new
        for h in range(len(last[0])-1):quad(last[0][h],last[1][h],last[1][h+1],last[0][h+1])
    V=np.array(V);F=_wind(F)
    if level<0 or level%1 not in (0,.5):raise ValueError('level must be a nonnegative half-integer')
    for _ in range(int(level)):V,F=subdivide(V,F)
    if level%1:V,F=subdivide(V,F,.121/(2**int(level)))
    return V,F

def check(V,F):
    assert len(np.unique(np.round(V,12),axis=0))==len(V)
    assert np.array_equal(np.unique(F),np.arange(len(V)))
    directed=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]])
    key=directed[:,0]*len(V)+directed[:,1]
    assert len(np.unique(key))==len(key)
    assert np.array_equal(np.sort(key),np.sort(directed[:,1]*len(V)+directed[:,0]))
    assert len(V)-len(key)//2+len(F)==2
    A,B,C=V[F].transpose(1,0,2)
    normal=np.cross(B-A,C-A)
    assert size(normal).min()>1e-12
    volume=np.sum(A*normal)/6
    assert volume>0
    chord=size(V[directed[:,0]]-V[directed[:,1]])
    return len(V),len(F),volume,chord.min(),chord.max(),size(normal).sum()/2

def volume_formula(fin,inlet,exhaust):
    # Independent sums of regular polygon, taper, rectangular and prismatic volumes.
    def side_area(tag):
        a,b,span,x0,x1,_=PLAN[tag]
        return .5*((b-a)*.12+x1-x0)*span
    thickness=2*R*np.sin(np.pi/N)
    base=3*R**2*(1.56+.36/3)
    panels=0 if fin=='none' else 4*side_area('swept' if fin=='wing' else fin)
    if fin=='wing':panels+=2*side_area('wing')
    pocket=(inlet!='none')*.12*.075
    aft={'flat':0,'straight':3*.075**2*.18,'taper':.18*(.075**2+.075*.045+.045**2)}[exhaust]
    return base+thickness*(panels-pocket)-aft

if __name__=='__main__':
    for args in product(FINS,PORTS,AFT):
        checks=[check(*mesh(*args,level=l)) for l in (0,.5,1,1.5)]
        assert all(abs(r[2]-volume_formula(*args))<1e-14 for r in checks)
        assert np.ptp([r[2] for r in checks])<1e-14 and np.ptp([r[5] for r in checks])<1e-13
        print(*args,'triangles',*[r[1] for r in checks],'volume',round(checks[0][2],8),'edge max',*[round(r[4],5) for r in checks])
