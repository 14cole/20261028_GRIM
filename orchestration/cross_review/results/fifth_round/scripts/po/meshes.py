"""meshes.py TREE GHZ...: one wing with rounded edges (radius .125 in, planform with a round tip) in very different meshes: new rule on each less new rule on the finest"""
from flat import *
P=rounded_poly([(0,0),(-14,0),(-15,12),(-10,12)],(0,0,1.,2.)); r=.125
az=np.arange(-180,180,3.); L=np.r_[around(az,0),around(az,10),around(az,30)]; G=[float(a) for a in sys.argv[2:]] or [1.5,3.,6.]
def cad(P,r,n,corner_deg):      # few triangles as from CAD: strips over whole edges, flat faces as a fan from Delaunay without inner points
    return slab(P,r,n,None,inner=False,corner_deg=corner_deg)
rng=np.random.default_rng(3)
def tj(t,k,seed=1):
    q=np.random.default_rng(seed); t=[np.array(x) for x in t]
    for i in q.choice(len(t),k,replace=False):
        a,b,c=t[i]; m=(a+b)/2; t[i]=np.array([a,m,c]); t.append(np.array([m,b,c]))
    return np.array(t)
def longest_split(t,times,seed=2):
    """split sides on both triangles at once (proper): random refinement, leaves slivers"""
    q=np.random.default_rng(seed); t=[tuple(map(tuple,np.round(x,12))) for x in t]
    from collections import defaultdict
    for _ in range(times):
        i=q.integers(len(t)); a,b,c=t[i]; k=q.integers(3); a,b,c=(t[i][(k+j)%3] for j in range(3)); s=q.uniform(.05,.95); m=tuple(np.round(np.array(a)+s*(np.array(b)-np.array(a)),12))
        js=[j for j in range(len(t)) if a in t[j] and b in t[j]]
        new=[]
        for j in js:
            u=t[j]; k=u.index(a); 
            if u[(k+1)%3]==b: c2=u[(k+2)%3]; new+=[(a,m,c2),(m,b,c2)]
            else: c2=u[(k+1)%3]; new+=[(b,m,c2),(m,a,c2)] if u[(k+2)%3]==b else []
        t=[x for j,x in enumerate(t) if j not in js]+new
    return np.array(t,float)
ref=slab(P,r,16,.5,corner_deg=10)
M={'16 steps, .5 in':ref,'2 steps':slab(P,r,2,1.,corner_deg=30),'3 steps':slab(P,r,3,1.,corner_deg=30),'4 steps':slab(P,r,4,1.,corner_deg=30),'5 steps':slab(P,r,5,1.,corner_deg=30),'6 steps':slab(P,r,6,1.),'8 steps, .2 in':slab(P,r,8,.2),
 'CAD 6 steps':cad(P,r,6,30.),'CAD 12 steps':cad(P,r,12,15.),'CAD 24 steps':cad(P,r,24,7.5),'CAD 48 steps':cad(P,r,48,5.),'6 steps shaken':slab(P,r,6,.7,shake=.4),
 'uneven steps':slab(P,r,0+7,.7,angles=[90,80,30,10,-5,-60,-85,-90]),'very uneven steps':slab(P,r,5,.7,angles=[90,88,40,-45,-89,-90]),
 'CAD 6 randomly split 150':longest_split(cad(P,r,6,30.),150),'6 steps, 40 T-joints':tj(slab(P,r,6,1.),40)}
A={}
for name,t in M.items():
    s=MeshShape(t); B=MeshBody(s,bounces=1); A[name]=[lev(B,L,G,q) for q in (False,True)]
b=A['16 steps, .5 in'][1]
for name,(o,n) in A.items():
    out=[]
    for f,g in enumerate(G):
        for k,p in ((1,'HH'),(0,'VV')):
            some=b[:,f,k]>b[:,f,k].max()-20; d=np.abs(n-b)[some,f,k]; q=np.abs(o-b)[some,f,k]
            out.append(f'{g:g} {p} {np.sqrt((d**2).mean()):4.2f} max{d.max():5.1f} >3dB {100*np.mean(d>3):3.0f}% (old rms {np.sqrt((q**2).mean()):4.1f})')
    print(f'{name:24s} {len(M[name]):6d} tri open {MeshShape(M[name]).open_part_count} | '+' | '.join(out),flush=True)
