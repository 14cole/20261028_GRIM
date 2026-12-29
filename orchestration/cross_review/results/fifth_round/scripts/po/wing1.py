"""wing1.py TREE GHZ [which]: wings with rounded edges and tips against MoM; nose at +x"""
from flat import *
from mom import *
g=float(sys.argv[2]); which=sys.argv[3] if len(sys.argv)>3 else 'swept'
wl=11.80285/g
SH={'swept':([(0,0),(-8,0),(-9,6),(-6,6)],0,.125),           # x nose; LE from (0,0) to (-6,6): 45 deg
    'swept, tip corner round':([(0,0),(-8,0),(-9,6),(-6,6)],(0,0,1.,1.),.125),
    'tapered radius':([(0,0),(-8,0),(-9,6),(-6,6)],0,(.175,0,-.02)),
    'delta':([(0,0),(-8,-5),(-8,5)],0,.125),
    'ellipse':([(4*math.cos(a),2.5*math.sin(a)) for a in np.linspace(0,2*np.pi,49)[:-1]],0,.125),
    'rect':([(3,-4),(3,4),(-3,4),(-3,-4)],0,.125)}
P,cr,r=SH[which]; P=rounded_poly(P,cr) if np.any(cr) else np.array(P,float)
az=np.arange(-90,91,5.); 
mt=slab(P,r,4,wl/9,corner_deg=45); o_,p_=closed(mt)
for el in (0,20.):
    L=around(az,el)
    if el==0: m=Mom(mt,g); from ghost_backend.assembly.line_expansion import _pol_unit_vectors
    v,h=_pol_unit_vectors(L); f=m.fields(L,v,h); f=db(f)
    if el==0: print(f'{which} {g} GHz: r={r} MoM {m.N} unknowns {m.fill:.0f}+{m.solve:.0f} s open {m.open}, PO open parts {o_}')
    res={}
    for n in (3,6,12):
        t=slab(P,r,n,wl/4,corner_deg=90/n*1.0)
        B=MeshBody(MeshShape(t),bounces=1); res[n]=[lev(B,L,g,q)[:,0] for q in (False,True)]
    sharp=slab(P,r,1,wl/4,corner_deg=30)
    for k,p in ((1,'HH'),(0,'VV')):
        ex=f[:,k]; some=ex>ex.max()-20
        print(f' el {el:g} {p}: peak {ex.max():.1f}, mean dB off (rms) within 20 dB | '+' | '.join(f'{n} steps old {np.mean((o-ex[:,None]*0-f)[some,k]):+5.1f} ({np.sqrt(np.mean((o-f)[some,k]**2)):4.1f}) new {np.mean((w-f)[some,k]):+5.1f} ({np.sqrt(np.mean((w-f)[some,k]**2)):4.1f}) r>w {int(((np.abs(o-f)<=3)&(np.abs(w-f)>3))[some,k].sum())} w>r {int(((np.abs(o-f)>3)&(np.abs(w-f)<=3))[some,k].sum())}/{int(some.sum())}' for n,(o,w) in res.items()))
        if '-v' in sys.argv: print('   az ',row(az)); print('   ex ',row(ex)); print('   old',drow((res[12][0]-f)[:,k])); print('   new',drow((res[12][1]-f)[:,k]))
