"""wing2.py TREE GHZ which...: as wing1, but on fine looks, with the square-cut plate of the same outline as a further yardstick"""
from flat import *
from mom import *
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
g=float(sys.argv[2]); wl=11.80285/g
SH={'swept':([(0,0),(-8,0),(-9,6),(-6,6)],0,.125),'tapered radius':([(0,0),(-8,0),(-9,6),(-6,6)],0,(.175,0,-.02)),
    'delta':([(0,0),(-8,-5),(-8,5)],0,.125),'ellipse':([(4*math.cos(a),2.5*math.sin(a)) for a in np.linspace(0,2*np.pi,49)[:-1]],0,.125),
    'disk':([(4*math.cos(a),4*math.sin(a)) for a in np.linspace(0,2*np.pi,65)[:-1]],0,.125),
    'rect':([(3,-4),(3,4),(-3,4),(-3,-4)],0,.125),'rect round corners':([(3,-4),(3,4),(-3,4),(-3,-4)],1.5,.125),'swept, round tip':([(0,0),(-8,0),(-9,6),(-6,6)],(0,0,1.,1.5),.125),
    'big swept':([(0,0),(-14,0),(-15,12),(-10,12)],(0,0,1.,2.),.125)}
for which in sys.argv[3:]:
    P,cr,r=SH[which]; P=rounded_poly(P,cr) if np.any(cr) else np.array(P,float); az=np.arange(-180,180,3.)
    m=Mom(slab(P,r,4,wl/9,corner_deg=45),g); print(f'{which} {g} GHz MoM {m.N} unknowns')
    for el in (0,10,30.,60.):
        L=around(az,el); v,h=_pol_unit_vectors(L); f=db(m.fields(L,v,h)); res={}
        for n in (1,3,6,12):
            t=slab(P,r,n,wl/4,corner_deg=30 if n<3 else 90/n)
            B=MeshBody(MeshShape(t),bounces=1); res[n]=[lev(B,L,g,q)[:,0] for q in (False,True)]
        for k,p in ((1,'HH'),(0,'VV')):
            ex=f[:,k]; some=ex>ex.max()-20
            print(f'  el {el:2g} {p} peak {ex.max():5.1f} mean/rms off: '+' | '.join(('square cut old ' if n==1 else f'{n:2d} st old ')+f'{np.mean((o-f)[some,k]):+5.1f}/{np.sqrt(np.mean((o-f)[some,k]**2)):4.1f}'+(f' new {np.mean((w-f)[some,k]):+5.1f}/{np.sqrt(np.mean((w-f)[some,k]**2)):4.1f} r>w {int(((np.abs(o-f)<=3)&(np.abs(w-f)>3))[some,k].sum()):2d} w>r {int(((np.abs(o-f)>3)&(np.abs(w-f)<=3))[some,k].sum()):2d}/{int(some.sum())}' if n>1 else '') for n,(o,w) in res.items()),flush=True)
