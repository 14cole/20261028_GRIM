"""hem.py TREE GHZ RHO BACK: open sheet 8 x 6 in with one edge rolled back on itself (hem), against my moment method; front looks"""
from flat import *
from mom import *
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
g,rho,back=(float(v) for v in sys.argv[2:5]); Y=6.
def sheet(line,ny):
    ys=np.linspace(0,Y,ny+1); out=[]
    for (x0,z0),(x1,z1) in zip(line,line[1:]):
        for a,b in zip(ys,ys[1:]): p,q,r,s=(x0,a,z0),(x1,a,z1),(x1,b,z1),(x0,b,z0); out+=[(p,q,r),(p,r,s)]
    return np.array(out)*INCH
def line(n,flat,bk): return [(x,0.) for x in np.linspace(-8,0,flat+1)]+[tuple(p) for p in arc(0,rho,rho,-90,180,n)[1:]]+([(x,2*rho) for x in np.linspace(0,-back,bk+1)[1:]] if back else [])
az=np.arange(-75,76,7.5); wl=11.80285/g
flip=len(sys.argv)>5 and sys.argv[5]=='flip'
for el in (-50.,-20.,-4.,4.,20.,50.):
    L=around(az,el); v,h=_pol_unit_vectors(L); a,b=(db(Mom(sheet(line(*q),ny),g).fields(L,v,h)) for q,ny in (((3,20,max(1,int(back/.2))),15),((5,24,max(1,int(back/.12))),22))); some=b>b.max(0)-20
    f=sheet([(-8.,0.),(0.,0.)],1); f=f[:,::-1] if flip else f; c=db(Mom(sheet([(x,0.) for x in np.linspace(-8,0,21)],15),g).fields(L,v,h)); d=lev(f,L,g,True)[:,0]-c; sc=c>c.max(0)-20
    print(f'el {el:g} flat sheet without hem less its exact: HH mean {d[sc[:,1],1].mean():+.1f} VV mean {d[sc[:,0],0].mean():+.1f}; hem changes the exact level by HH {(b-c)[some[:,1],1].mean():+.1f} VV {(b-c)[some[:,0],0].mean():+.1f}')
    for n in (3,12):
        t=sheet(line(n,1,1),1); t=t[:,::-1] if flip else t; o,w=(lev(t,L,g,q)[:,0]-b for q in (False,True))
        print(f'el {el:g} hem radius {rho} in, back {back} in, {n:2d} steps; MoM meshes differ rms {np.sqrt(((a-b)[some]**2).mean()):.1f}: '+' | '.join(f'{p} before mean {o[some[:,j],j].mean():+.1f} rms {np.sqrt((o[some[:,j],j]**2).mean()):.1f}, after mean {w[some[:,j],j].mean():+.1f} rms {np.sqrt((w[some[:,j],j]**2).mean()):.1f}, r>w {int((some[:,j]&(np.abs(o[:,j])<=3)&(np.abs(w[:,j])>3)).sum())} w>r {int((some[:,j]&(np.abs(o[:,j])>3)&(np.abs(w[:,j])<=3)).sum())} of {int(some[:,j].sum())}' for j,p in ((1,'HH'),(0,'VV'))),flush=True)
