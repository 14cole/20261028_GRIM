"""ringmom.py TREE RADIUS_MEAN LENGTH THICK GHZ REAR [bounces]: open tube (ring wing, duct) with rounded lips against MoM"""
from shapes17 import *
from mom import *
A,l,h,g=(float(v) for v in sys.argv[2:6]); rear=sys.argv[6]
asp=np.r_[0,1,2,3,5,7,np.arange(10,91,5.)]; L=looks3(asp,.02)
def ring(A,l,h,n,rear,cells=1):
    r=h/2; f=[tuple(p) for p in arc(A,-r,r,180,-180,n)]
    if rear=='round': b=[tuple(p) for p in arc(A,-l+r,r,0,-180,n)]
    elif rear=='square': b=[(A+r,-l),(A-r,-l)]
    else: b=[(A,-l)]
    p=f+b+[f[0]]; out=[p[0]]
    for a,b in zip(p,p[1:]):
        m=max(1,round(math.dist(a,b)/cells)); out+=[(a[0]+(b[0]-a[0])*i/m,a[1]+(b[1]-a[1])*i/m) for i in range(1,m+1)]
    return out
wl=11.80285/g; side=wl/float(sys.argv[7] if len(sys.argv)>7 else 9)
sides=int(2*math.pi*A/side)
f,m=exact_mom(turned(ring(A,l,h,3,rear,side),sides),g,L); print(f'ring {A} radius, {l} long, {h} thick, rear {rear}, {g} GHz: lip radius {h/2/wl:.3f} wl; MoM {m.N} unknowns, {m.fill:.0f}+{m.solve:.0f} s, open {m.open}')
P={}
for n,s in ((6,64),(12,120)):
    t=turned(ring(A,l,h,n,rear,1.),s)
    for b in (1,None):
        B=MeshBody(MeshShape(t),bounces=b); P[n,b]=[lev(B,L,g,r)[:,0] for r in (False,True)]
print('asp         ',row(asp))
for k,p in ((1,'HH'),(0,'VV')):
    print(p,'MoM      ',row(f[:,k]))
    for (n,b),(o,w) in P.items(): print(f'  {n:2d} st b{str(b)[:4]:4s} old',drow((o-f)[:,k])); print(f'               new',drow((w-f)[:,k]))
