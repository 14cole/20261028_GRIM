"""rimfreq.py TREE LENGTH RADIUS FILLET STEPS SIDES GHZ...: rear rim fillet of a rocket seen from the nose, less GHOST's exact answer of the same outline; old, new, new with the in-memory patch, and the rim drawn sharp"""
from shapes17 import *
from patched import *
Lz,Rb,r=(float(v) for v in sys.argv[2:5]); n,sides=int(sys.argv[5]),int(sys.argv[6]); asp=np.array([0,1.,2,3,5,8]); L3=looks3(asp,.02)
def rbody(r,n): return ogive(Rb,4*Rb,24)+[(Rb,-Lz+r)]+([tuple(p) for p in arc(Rb-r,-Lz+r,r,0,-90,n)[1:]] if r else [])+[(0.,-Lz)]
ts,t=(turned(rbody(*a),sides) for a in ((0,0),(r,n)))
print(f'rocket {Lz:g} in long, {2*Rb:g} in wide, rim fillet {r:g} in ({r*25.4:.1f} mm) in {n} steps, {sides} sides, {len(t)} triangles; strips {r*math.pi/2/n:.4f} in, limit 1e-4 x length = {1e-4*Lz:.4f} in; aspect',row(asp))
for g in [float(v) for v in sys.argv[7:]]:
    ex=exact3(rbody(0,0),g,asp); s,o,w=(lev(x,L3,g,q)[:,0]-ex for x,q in ((ts,True),(t,False),(t,True)))
    with fix(): p=lev(t,L3,g)[:,0]-ex
    for k,q in ((1,'HH'),(0,'VV')): print(f'{g:5.2f} GHz {q} exact(sharp rim) {row(ex[:,k])} | sharp drawn {drow(s[:,k])} | before {drow(o[:,k])} | AFTER {drow(w[:,k])} | after, patched {drow(p[:,k])}',flush=True)
