"""runout.py TREE GHZ RMAX: slab 8 x 5 x 1 in, one long edge with a fillet that runs out from RMAX to nothing; less the slab drawn sharp"""
from flat import *
g,rm=float(sys.argv[2]),float(sys.argv[3]); LX,W,H=8.,5.,1.
def sec(r,n): return [(0.,0.),(W,0.),(W,H-r)]+[tuple(p) for p in arc(W-r,H-r,r,0,90,n)[1:]]+[(0.,H)]
def loft(rs,n):
    xs=np.linspace(0,LX,len(rs)); S=[np.c_[np.full(5+n-1,x) if False else np.full(len(sec(r,n)),x),np.array(sec(r,n))] for x,r in zip(xs,rs)]; out=[]
    for a,b in zip(S,S[1:]):
        m=len(a)
        for i in range(m):
            j=(i+1)%m; out+=[(a[i],b[i],b[j]),(a[i],b[j],a[j])]
    for s,w in ((S[0],1),(S[-1],-1)):
        for i in range(1,len(s)-1): out.append((s[0],s[i],s[i+1])[::w])
    t=np.array(out)*INCH; A=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1); t=t[A>1e-14]
    return t if np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()>0 else t[:,::-1]
az=np.arange(0,360,5.); L=np.concatenate([around(az,e) for e in (3.,20,45,70)]); ref=lev(loft([0,0],1),L,g)[:,0]; some=ref>ref.max(0)-20
print(f'{g} GHz, fillet {rm} in = {rm*g/11.80285:.3f} wl running out to 0; closed',closed(loft([rm,0],6)))
for k in (1,3,12):
    for n in (3,6,12):
        for name,rs in (('runs out linearly',np.linspace(rm,0,k+1)),('constant, then sharp from the middle',np.where(np.linspace(0,1,2*k+1)<.5,rm,0)),('constant',np.full(k+1,rm))):
            t=loft(list(rs),n); o,w=(lev(t,L,g,q)[:,0]-ref for q in (False,True)); print(f'  {k:2d} stretches {n:2d} steps {name:37s} less sharp: '+' | '.join(f'{p} before rms {np.sqrt((o[some[:,j],j]**2).mean()):.1f} max {np.abs(o[some[:,j],j]).max():.1f}, after rms {np.sqrt((w[some[:,j],j]**2).mean()):.2f} max {np.abs(w[some[:,j],j]).max():.1f}' for j,p in ((1,'HH'),(0,'VV'))),flush=True)
