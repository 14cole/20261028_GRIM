"""lastcheck.py TREE: the exact answers of finding 1 with the tiny fillet itself drawn (24 steps) instead of a sharp edge"""
from shapes17 import *
ang=np.array([0,1,2,3,5,7.,10]); Lx,H=240.,4.
def body(r,n):
    p=[(0.,0.),(-3*H,H/2)]
    p+= [tuple(q) for q in arc(-Lx+r,H/2-r,r,90,90,n)]+[tuple(q) for q in arc(-Lx+r,-H/2+r,r,180,90,n)] if r else [(-Lx,H/2),(-Lx,-H/2)]
    return orient(p+[(-3*H,-H/2)])
for g in (1.5,3.):
    a,b=exact2(body(0,0),g,ang),exact2(body(.04,12),g,ang); t=extruded(body(.04,6),2.); o,w=(lev(t,looks2(ang),g,q)[:,0]-20*math.log10(2)-b for q in (False,True))
    print(f'flat body 240 x 4 in, {g} GHz, angle',row(ang)); print('  exact VV, drawn sharp   ',row(a[:,0])); print('  exact VV, r .04 in fillet',row(b[:,0])); print('  6 steps: before-exact',drow(o[:,0]),'| after-exact',drow(w[:,0])); print('  HH    : before-exact',drow(o[:,1]),'| after-exact',drow(w[:,1]),flush=True)
asp=np.array([0,1.,2,3,5]); Lz,Rb=240.,4.
def rbody(r,n): return ogive(Rb,4*Rb,24)+[(Rb,-Lz+r)]+([tuple(p) for p in arc(Rb-r,-Lz+r,r,0,-90,n)[1:]] if r else [])+[(0.,-Lz)]
for g in (1.5,):
    a,b=exact3(rbody(0,0),g,asp),exact3(rbody(.04,6),g,asp); print(f'rocket 240 in, {g} GHz: exact HH drawn sharp',row(a[:,1]),'| with the .04 in fillet',row(b[:,1]),'| VV',row(a[:,0]),'|',row(b[:,0]),flush=True)
