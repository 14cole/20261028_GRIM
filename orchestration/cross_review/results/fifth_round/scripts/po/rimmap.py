"""rimmap.py TREE LENGTH GHZ SIDES...: level near the nose of a rocket 8 in wide with a tiny fillet on its rear rim, less that of the same rocket with the rim drawn sharp"""
from shapes17 import *
Lz,g=float(sys.argv[2]),float(sys.argv[3]); Rb=4.; asp=np.array([0,.5,1,2.,3.]); L=looks3(asp,.02)
def body(r,n): return ogive(Rb,4*Rb,24)+[(Rb,-Lz+r)]+([tuple(p) for p in arc(Rb-r,-Lz+r,r,0,-90,n)[1:]] if r else [])+[(0.,-Lz)]
for sides in [int(a) for a in sys.argv[4:]]:
    ref=lev(turned(body(0,0),sides),L,g)[:,0]
    print(f'{Lz:g} in long, {sides} sides, {g:g} GHz; limit {1e-4*Lz:.4f} in; sharp drawn HH',row(ref[:,1]),' looks',row(asp))
    for r in (.03,.04,.0625,.09,.125):
        for n in (3,6,8,12,16,24,45):
            t=turned(body(r,n),sides); s=MeshShape(t); o,w=(lev(MeshBody(s,bounces=1),L,g,q)[:,0]-ref for q in (False,True)); bad=np.abs(w).max()>3
            if bad or '-a' in sys.argv: print(f'   r {r:6.4f} in {n:2d} steps ({90/n:4.1f} deg, strips {r*math.pi/2/n:.4f} in): old HH {drow(o[:,1])} VV {drow(o[:,0])} | new HH {drow(w[:,1])} VV {drow(w[:,0])}  {"<<< old right, new wrong" if np.abs(o).max()<=3 else ""}',flush=True)
