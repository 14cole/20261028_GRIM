"""rimrange.py TREE LENGTH GHZ: which rear-rim fillets of a rocket 8 in wide lose their edge; HH at 0-3 deg, mean less GHOST's exact answer"""
from shapes17 import *
from patched import *
Lz,g=float(sys.argv[2]),float(sys.argv[3]); Rb=4.; asp=np.array([0,1.,2,3]); L3=looks3(asp,.02)
def rbody(r,n): return ogive(Rb,4*Rb,24)+[(Rb,-Lz+r)]+([tuple(p) for p in arc(Rb-r,-Lz+r,r,0,-90,n)[1:]] if r else [])+[(0.,-Lz)]
ex=exact3(rbody(0,0),g,asp); s=(lev(turned(rbody(0,0),120),L3,g)[:,0]-ex)[:,1].mean(); print(f'{Lz:g} in long, {g:g} GHz, 120 sides, HH mean over 0-3 deg less exact; drawn sharp {s:+.1f}; before > after')
for r in np.array([1.,1.25,1.4,1.6,1.8,2,2.2,2.5,3,4])*1e-4*Lz:
    out=[]
    for n in (3,4,6,8,12,24):
        t=turned(rbody(r,n),120); o,w=((lev(t,L3,g,q)[:,0]-ex)[:,1].mean() for q in (False,True)); out.append(f'{n:2d} steps {o:+5.1f} > {w:+5.1f}{" <<" if w<o-3 else ""}')
    print(f'  r {r:.4f} in = {r/Lz*1e4:.2f}e-4 of the length: '+' | '.join(out),flush=True)
