"""FINDING, long shapes: a rib (0.08 in thick, 1/8 in high, half-round top) and a doubler (1/8 in thick, corners rounded 0.04 in) on a plate, feet sharp. Without bounces and with all. f1_ribs.py TREE"""
from lib import *
a2=open('a2.py').read().split("part=sys.argv[2]")[0].split('from lib import *')[1]; exec(a2)
ang=np.arange(0,181,4.); L=looks2(ang); w=3.
shapes={'rib .08 x .125 in':rounded([(-3,0),(-.04,0),(-.04,.125),(.04,.125),(.04,0),(3,0),(2.5,-.5),(-2.5,-.5)],[0,0,.03999,.03999,0,0,0,0],6),
 'doubler 1/8 in':rounded([(-6,-.25),(-5,0),(-w/2,0),(-w/2,.125),(w/2,.125),(w/2,0),(5,0),(6,-.25),(5,-.5),(-5,-.5)],[0,0,0,.04,.04,0,0,0,0,0],6)}
for name,p in shapes.items():
    p=orient(p); t=extruded(p)
    for g in (1.5,3.):
        ex=exact2(p,g,ang); some=ex>ex.max(0)-20
        for b in (1,None):
            body=MeshBody(MeshShape(t),bounces=b); row=[]
            for lab,r in (('old',False),('new',True)):
                d=db(field(body,L,g,r)[:,0,:2],2.)-ex; row.append(f'{lab} '+' '.join(f'{q} {d[some[:,k],k].mean():+.1f} max {np.abs(d[some[:,k],k]).max():.1f} {100*np.mean(np.abs(d[some[:,k],k])<=3):.0f}%' for q,k in (('HH',1),('VV',0))))
            print(f'{name}, {g} GHz, bounces {b}: '+' | '.join(row),flush=True)
