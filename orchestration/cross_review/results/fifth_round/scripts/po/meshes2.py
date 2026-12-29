"""meshes2.py TREE GHZ: the wing of meshes.py, CAD mesh against fine mesh and MoM, by elevation"""
from flat import *
from mom import *
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
P=rounded_poly([(0,0),(-14,0),(-15,12),(-10,12)],(0,0,1.,2.)); r=.125; g=float(sys.argv[2]); wl=11.80285/g
az=np.arange(-180,180,3.); 
m=Mom(slab(P,r,4,wl/8.5,corner_deg=45),g); print('MoM',m.N,'unknowns')
M={'fine 16 st':slab(P,r,16,.5,corner_deg=10),'CAD 6 st':slab(P,r,6,None,inner=False,corner_deg=30.),'CAD 12 st':slab(P,r,12,None,inner=False,corner_deg=15.),'CAD 24 st':slab(P,r,24,None,inner=False,corner_deg=7.5)}
for el in (0,1.,3.,10,20,30,-10):
    L=around(az,el); v,h=_pol_unit_vectors(L); f=db(m.fields(L,v,h)); print(f'el {el}: peak HH {f[:,1].max():.1f} VV {f[:,0].max():.1f}')
    for name,t in M.items():
        B=MeshBody(MeshShape(t),bounces=1); o,n=(lev(B,L,g,q)[:,0] for q in (False,True)); out=[]
        if name=='fine 16 st': b=n
        for k,p in ((1,'HH'),(0,'VV')):
            some=f[:,k]>f[:,k].max()-20; rr=lambda x: f'{x[some,k].mean():+5.1f}/{np.sqrt((x[some,k]**2).mean()):4.1f}'
            i=np.argmax(np.where(some,np.abs(n-b)[:,k],0)); out.append(f'{p} old {rr(o-f)} new {rr(n-f)} | new less fine {rr(n-b)}, most at az {az[i]:.0f}: MoM {f[i,k]:.1f} old {o[i,k]:.1f} new {n[i,k]:.1f} fine {b[i,k]:.1f}')
        print(f'   {name:10s} '+' || '.join(out),flush=True)
