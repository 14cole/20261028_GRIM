"""t27.py TREE: a band 80 mm long, 1 mm thick, 2 mm off a rocket 2 m long; and levels of nothing: only what is said"""
from bod import *
L,R=2.,.1; plain=[*ogive(L,R,.6,12),(R,0),(0,0)]
for g,t in ((2.,1.),(1.5,1.),(3.,2.5),(2.,2.5),(4.5,1.)):
    T=np.concatenate([rev(plain,24,0,None),rev(tube(R+g/1e3,R+(g+t)/1e3,.3,.38),28,2,None)])
    try: b=rb.find_round_body(MeshShape(np.asarray(T,np.float32).astype(float)).triangles); print(TREE,'gap',g,'thickness',t,'taken, radius',1e3*b.outline[:,0].max().round(4))
    except Exception as e: print(TREE,'gap',g,'thickness',t,type(e).__name__,str(e)[:140])
