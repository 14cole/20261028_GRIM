"""border4.py TREE: coated front patch that reaches d inches past the rounding onto the flat skin; metal behind it"""
import sys
src=open('border3.py').read().split("print('less exact; angle'")[0]; exec(src)
def plate3(r,n,d): f=[tuple(p) for p in arc(c/2-r,0,r,90,-180,n)]; b=[tuple(p) for p in arc(-c/2+r,0,r,270,-180,n)]; return f,b,(c/2-r-d,-r),(c/2-r-d,r)
ang=np.array([0,3.,6,10,15,20,30,40,60]); thick,g,z1,z2=.25,3.,300+0j,1e-3+0j; r=thick/2; print('300 ohm front on a metal plate 8 x .25 in, 3 GHz; less exact; angle',row(ang))
for d in (.05,.2,.4,1.):
    f,b,lo,hi=plate3(r,24,d); ex=geo2([([hi]+f+[lo],z1),([lo]+b+[hi],z2)],g,ang)
    for n in (3,6,12):
        f,b,lo,hi=plate3(r,n,d); t=extruded(orient([hi]+f+[lo]+b),2.); m=t.mean(1)/INCH; cap=np.abs(m[:,2])*0; s=np.where(m[:,0]>c/2-r-d,1,2)
        o,w=(db(field(MeshBody(MeshShape(t,skin=s),bounces=1),looks2(ang),g,q,impedance=np.array([[z1/376.73],[z2/376.73]]))[:,0,:2],2.)-ex for q in (False,True))
        print(f'patch {d:4.2f} in = {d*g/11.80285:.3f} wl past it, {n:2d} steps HH before {drow(o[:,1])} | after {drow(w[:,1])} || VV before {drow(o[:,0])} | after {drow(w[:,0])}',flush=True)
