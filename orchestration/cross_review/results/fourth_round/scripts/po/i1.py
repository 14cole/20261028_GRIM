"""Invariances. Largest change in dB at looks within 20 dB of the peak, VV HH, new rule and old."""
from lib import *
shapes=load(R/'PO_thin_edges/shapes.py') if 0 else None
sys.argv=[sys.argv[0],sys.argv[1]]
shapes=load(R/'PO_thin_edges/shapes.py'); box=load(R/'UPD-212/rounded_block.py')['block']
def rocket_fillet(r=.125,steps=5,sides=60,seed=3,shaken=.3):
    prof=[tuple(map(float,p)) for p in ogive(3,12,30)]+[(3.,-30.)]+[tuple(p) for p in arc(3-r,-30-r+0,r,0,-90,steps)[1:]]+[(0.,-30-r)]
    return RIMS['rings'](prof,sides,shaken,seed)
rng=np.random.default_rng(5)
def split4(t):
    a,b,c=t[:,0],t[:,1],t[:,2]; ab,bc,ca=(a+b)/2,(b+c)/2,(c+a)/2
    return np.concatenate([np.stack(x,1) for x in ((a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca))])
def rz(v,d): c,s=math.cos(math.radians(d)),math.sin(math.radians(d)); return v@np.array([[c,s,0],[-s,c,0],[0,0,1]])
az,el=np.meshgrid(np.arange(0,360,13.),[0.,20.],indexing='ij'); az,el=np.radians(az.ravel()),np.radians(el.ravel())
L=np.stack([np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el)],1)
CASES={'block, 3 steps':(box((4,1.5,.6),1/16,3),(1.5,3,6)),'block, 8 steps':(box((4,1.5,.6),1/16,8,3),(1.5,3,6)),
 'swept fin, uneven, 6 steps':(shapes['fin'](steps=6,**shapes['FINS']['the same with uneven triangles']),(1.5,3,6)),
 'round body, rim fillet, uneven':(rocket_fillet(),(1.5,3,6))}
def lev(t,l,g,r): return db(field(t,l,g,r)[...,:2])
for name,(t,G) in CASES.items():
    t=np.asarray(t,float); G=np.array(G,float)
    base={r:lev(t,L,G,r) for r in (True,False)}
    def told(what,make,shift=0.):
        row=[]
        for r in (True,False):
            d=make(r)-shift-base[r]; some=base[r]>base[r].max(axis=0)-20
            row.append(' '.join(f'{np.abs(d[...,p])[some[...,p]].max():5.2f}' for p in (0,1)))
        print(f'{name:32s} {len(t):6d} tri {what:28s} new {row[0]} | old {row[1]}',flush=True)
    told('x2, half the frequency',lambda r:lev(t*2,L,G/2,r),6.0206)
    told('x3.7, frequency / 3.7',lambda r:lev(t*3.7,L,G/3.7,r),20*math.log10(3.7))
    told('turned 33 deg around z',lambda r:lev(rz(t,33),rz(L,33),G,r))
    M=np.array([1,-1,1.]); told('mirrored',lambda r:lev((t*M)[:,::-1],L*M,G,r))
    p=rng.permutation(len(t)); told('triangles shuffled',lambda r:lev(t[p],L,G,r))
    k=rng.integers(0,3,len(t)); told('corners shifted',lambda r:lev(np.stack([t[np.arange(len(t)),(k+i)%3] for i in range(3)],1),L,G,r))
    told('moved',lambda r:lev(t+[.0123,-.0456,.00789],L,G,r))
    told('split into four',lambda r:lev(split4(t),L,G,r))
    told('frequencies turned around',lambda r:lev(t,L,G[::-1],r)[:,::-1])
    told('each frequency alone',lambda r:np.concatenate([lev(t,L,[g],r) for g in G],1))
    told('with 0.4 GHz in the run',lambda r:lev(t,L,np.r_[.4,G],r)[:,1:])
