from shapes17 import *
from patched import *
asp=np.array([0,.5,1,2.,3.]); L3=looks3(asp,.02)
Lz,Rb,g=240.,4.,1.5
def rbody(r,n): return ogive(Rb,4*Rb,24)+[(Rb,-Lz+r)]+([tuple(p) for p in arc(Rb-r,-Lz+r,r,0,-90,n)[1:]] if r else [])+[(0.,-Lz)]
ref=lev(turned(rbody(0,0),120),L3,g)[:,0]
for r,n in ((.04,3),(.04,12),(.0625,45)):
    t=turned(rbody(r,n),120); o,w=(lev(t,L3,g,q)[:,0]-ref for q in (False,True))
    with fix(): p=lev(t,L3,g)[:,0]-ref
    for k,q in ((1,'HH'),(0,'VV')): print(f'rocket 240 in, 120 sides, rim {r} in {n} steps {q} less sharp: old {drow(o[:,k])} | new {drow(w[:,k])} | new, clear over every point of the way {drow(p[:,k])}',flush=True)
sys.argv=[sys.argv[0],sys.argv[1],'240','4','1.5','.04']
ang=np.array([0,1,2,3,5,7.,10,15,20,30]); Lx,H=240.,4.
def body(r,n):
    p=[(0.,0.),(-3*H,H/2)]
    p+= [tuple(q) for q in arc(-Lx+r,H/2-r,r,90,90,n)]+[tuple(q) for q in arc(-Lx+r,-H/2+r,r,180,90,n)] if r else [(-Lx,H/2),(-Lx,-H/2)]
    return orient(p+[(-3*H,-H/2)])
s=lev(extruded(body(0,0),2.),looks2(ang),g)[:,0]
for r,n in ((.04,3),(.04,12),(.0625,12),(.125,45),(.25,45)):
    t=extruded(body(r,n),2.); o,w=(lev(t,looks2(ang),g,q)[:,0]-s for q in (False,True))
    with fix(): p=lev(t,looks2(ang),g)[:,0]-s
    print(f'flat body 240 in, rear {r} in {n} steps VV less sharp: old {drow(o[:,0])} | new {drow(w[:,0])} | patched {drow(p[:,0])}',flush=True)
