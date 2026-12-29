"""t20.py TREE COUNT | compare: random one-solid bodies without fins (steps, boat tail, cavity, coated pieces, coarse and fine, turned, moved, inches, single precision); saves outline, material and what is taken out"""
import pickle
dots=lambda o: np.concatenate([p+(q-p)*np.linspace(0,1,2+int(np.linalg.norm(q-p)/2e-3))[:,None] for p,q in zip(o[:-1],o[1:])])
from bod import *
def dist(line,pts):
    a,d=line[:-1],np.diff(line,axis=0); t=np.clip(np.einsum('pij,ij->pi',pts[:,None]-a,d)/np.maximum((d*d).sum(1),1e-300),0,1); return float(np.linalg.norm(pts[:,None]-a-t[...,None]*d,axis=2).min(1).max())
if len(sys.argv)>2 and sys.argv[2]=='compare':
    a,b=(pickle.load(open(f't20_{t}.pkl','rb')) for t in ('v256','v265')); worst=[]; same=0
    for i in a:
        x,y=a[i],b[i]
        if isinstance(x,str) or isinstance(y,str): 
            same+= x==y; 
            if x!=y: print(i,'main:',x if isinstance(x,str) else 'taken','| new:',y if isinstance(y,str) else 'taken')
            continue
        ox,oy=x[0],y[0]; size=np.ptp(ox[:,1]); far=max(dist(p,q) for p,q in ((ox/size,dots(oy/size)),(oy/size,dots(ox/size)))); mat=[np.bincount(s,rb._surface(o)*size**0,minlength=3)/rb._surface(o).sum() for o,s in ((ox,x[1]),(oy,y[1]))]; d=max(abs(mat[0]-mat[1])); worst.append((far,d,i,y[2])); same+= far<2e-6 and d<1e-4 and y[2]==0
    print('bodies',len(a),'the same in both',same); print('largest differences (share of the length, share of the surface with another material, body, triangles taken out):',[(float('%.2g'%f),float('%.2g'%d),i,k) for f,d,i,k in sorted(worst,reverse=True)[:6]],'taken out in',sum(k>0 for *_,k in worst)); sys.exit()
out={}; t0=time.time()
for seed in range(int(sys.argv[2])):
    if time.time()-t0>95: break
    rng=np.random.default_rng(9000+seed); u=rng.uniform; L=u(.5,4); R=u(.03,.09)*L; H=L-u(2,6)*R; line=list(ogive(L,R,L-H,int(rng.integers(4,14)))) if rng.random()<.7 else [(0,L),(R,H)]; r=R; z=H
    for k in range(int(rng.integers(0,4))):
        z2=z*u(.4,.9); line.append((r,z2)); r2=r*u(.8,1.15); z=z2-(0 if rng.random()<.5 else u(.01,.1)*L); z=max(z,.05*L); line.append((r2,z)); r=r2
    line.append((r,0)); 
    if rng.random()<.5: w=u(.03,.4)*r; dp=u(.05,.6)*z; line+= [(r-w,0),(u(.3,1.)*(r-w),dp),(0,dp)]
    else: line.append((0,0))
    n=int(rng.choice([12,16,24,36,48,72,120])); T=rev(line,n,u(0,360),rng.choice([None,.05*L,.02*L])); mid=T.mean(1)[:,2]; skin=np.zeros(len(T),int)
    if rng.random()<.5: a0=sorted(u(0,L,2)); skin[(mid>a0[0])&(mid<a0[1])]=1
    q,_=np.linalg.qr(rng.normal(size=(3,3))); q=q*np.sign(np.linalg.det(q)); mv=rng.random()<.5
    if mv: T=T@q.T+u(-2,2,3)*L
    T=T*(1/.0254 if rng.random()<.5 else 1.); T=T.astype(np.float32).astype(float)
    try: sh=MeshShape(T,skin=skin); b=rb.find_round_body(sh.triangles,sh.skin); out[seed]='none' if b is None else (b.outline,b.skin,len(getattr(b,'drawn',())),b.mixed)
    except Exception as e: out[seed]=type(e).__name__
pickle.dump(out,open(f't20_{TREE}.pkl','wb')); print(TREE,len(out),'bodies',f'{time.time()-t0:.0f} s')
