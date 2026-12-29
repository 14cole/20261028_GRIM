"""features.py TREE GHZ: small features on a slab body against MoM: a raceway along it, a rib across, bosses, a blade; old and new"""
from flat import *
from mom import *
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
g=float(sys.argv[2]); wl=11.80285/g; nome=sys.argv[3:]
def grid_box(xs,ys,zs,solid):
    """closed voxel body: solid(i,j,k); faces between solid and empty as two triangles, corners shared"""
    X,Y,Z=map(np.asarray,(xs,ys,zs)); n=(len(X)-1,len(Y)-1,len(Z)-1); S=np.zeros((n[0]+2,n[1]+2,n[2]+2),bool)
    for i in range(n[0]):
        for j in range(n[1]):
            for k in range(n[2]): S[i+1,j+1,k+1]=solid((X[i]+X[i+1])/2,(Y[j]+Y[j+1])/2,(Z[k]+Z[k+1])/2)
    P=(X,Y,Z); out=[]
    for ax in range(3):
        u,v=(ax+1)%3,(ax+2)%3
        for idx in np.argwhere(S):
            for sg in (1,-1):
                q=idx.copy(); q[ax]+=sg
                if S[tuple(q)]: continue
                c=idx-1; f=c[ax]+(1 if sg>0 else 0); pts=[]
                for a,b in ((0,0),(1,0),(1,1),(0,1)):
                    p=np.zeros(3); p[ax]=P[ax][f]; p[u]=P[u][c[u]+a]; p[v]=P[v][c[v]+b]; pts.append(p)
                if sg<0: pts=pts[::-1]
                out+=[(pts[0],pts[1],pts[2]),(pts[0],pts[2],pts[3])]
    return np.array(out)*INCH
def axis(marks,side): 
    m=sorted(set(marks)); out=[m[0]]
    for a,b in zip(m,m[1:]): k=max(1,math.ceil((b-a)/side-1e-9)); out+=[a+(b-a)*i/k for i in range(1,k+1)]
    return out
LX,LY,LZ=10.,6.,1.
F={'plain':[], 'raceway along x, .25 high 1 wide':[(1,9,2.5,3.5,.25)],'raceway .5 high':[(1,9,2.5,3.5,.5)],'rib across, .25 high .5 wide':[(4.5,5,0,6,.25)],'three ribs across .25':[(2,2.5,0,6,.25),(4.5,5,0,6,.25),(7,7.5,0,6,.25)],
   'nine bosses .5x.5x.25':[(x,x+.5,y,y+.5,.25) for x in (2,4.75,7.5) for y in (1,2.75,4.5)],'blade 1.5 high .25 thick':[(4,6,2.875,3.125,1.5)],'step at the front edge .25':[(5,10,0,6,.25)],'step 1 in from the front .25':[(0,9,0,6,.25)]}
az=np.arange(0,181,5.)
for name in F:
    if nome and not any(q in name for q in nome): continue
    f=F[name]; h=max([b[4] for b in f]+[0]); xs=axis([0,LX]+[v for b in f for v in b[:2]],wl/8); ys=axis([0,LY]+[v for b in f for v in b[2:4]],wl/8); zs=axis([-LZ,0]+[b[4] for b in f],wl/8)
    solid=lambda x,y,z: (z<0) or any(b[0]<x<b[1] and b[2]<y<b[3] and z<b[4] for b in f)
    t=grid_box(xs,ys,zs,solid); m=Mom(t,g,most=8800); c=grid_box(axis([0,LX]+[v for b in f for v in b[:2]],2.),axis([0,LY]+[v for b in f for v in b[2:4]],2.),axis([-LZ,0]+[b[4] for b in f],2.),solid); B=MeshBody(MeshShape(c),bounces=None); e=B.edges_at([g])
    out=[]
    for el in (5,20,45.):
        L=around(az,el); v,hh=_pol_unit_vectors(L); ex=db(m.fields(L,v,hh)); o,w=(lev(B,L,g,q)[:,0] for q in (False,True))
        if el<30:
            print(name,'el',el,'az ',row(az))
            for k,p in ((0,'VV'),(1,'HH')): print('   ',p,'exact',row(ex[:,k])); print('       before-ex',drow((o-ex)[:,k])); print('       after-ex ',drow((w-ex)[:,k]))
        for k,p in ((1,'HH'),(0,'VV')):
            some=ex[:,k]>ex[:,k].max()-20; do,dn=np.abs(o-ex)[some,k],np.abs(w-ex)[some,k]
            out.append(f'el {el:g} {p} {np.sqrt((do**2).mean()):.1f}>{np.sqrt((dn**2).mean()):.1f} r>w {int(((do<=3)&(dn>3)).sum())} w>r {int(((do>3)&(dn<=3)).sum())}/{int(some.sum())}')
    print(f'{name:34s} {h/wl:.3f} wl high, MoM {m.N}: rms dB off old>new: '+' | '.join(out),flush=True)
