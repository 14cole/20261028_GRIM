"""longwedge.py TREE LENGTH HEIGHT GHZ: a long flat body with a sharp wedge nose, its rear edges with a tiny fillet, seen from the nose; exact 2-D"""
from shapes17 import *
Lx,H,g=(float(v) for v in sys.argv[2:5]); ang=np.array([0,1,2,3,5,7.,10,15,20,30])
def body(r,n):
    p=[(0.,0.),(-3*H,H/2)]
    p+= [tuple(q) for q in arc(-Lx+r,H/2-r,r,90,90,n)]+[tuple(q) for q in arc(-Lx+r,-H/2+r,r,180,90,n)] if r else [(-Lx,H/2),(-Lx,-H/2)]
    return orient(p+[(-3*H,-H/2)])
ex=exact2(body(0,0),g,ang); T=extruded(body(0,0),2.); s=lev(T,looks2(ang),g)[:,0]-20*math.log10(2)
print(f'{Lx:g} in long, {H:g} in high, {g:g} GHz, limit {1e-4*max(Lx,2/INCH):.4f} in; angle   ',row(ang)); 
for k,p in ((0,'VV'),(1,'HH')): print(' exact',p,row(ex[:,k])); print(' sharp drawn less exact',p,drow((s-ex)[:,k]))
for r in [float(a) for a in sys.argv[5].split(",")]:
    for n in (3,6,12,24,45):
        t=extruded(body(r,n),2.); o,w=(lev(t,looks2(ang),g,q)[:,0]-20*math.log10(2)-ex for q in (False,True))
        if np.abs(w-(s-ex)).max()>2 or '-a' in sys.argv:
            for k,p in ((0,'VV'),(1,'HH')): print(f'   r {r:6.4f} {n:2d} steps {p} old {drow(o[:,k])} | new {drow(w[:,k])}',flush=True)
