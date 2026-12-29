"""border5.py TREE: metal plate .25 in thick with a coated half-round front; its rear half-round or cut square; VV and HH less exact, 6 steps"""
import sys
src=open('border3.py').read().split("print('less exact; angle'")[0]; exec(src)
def shape(r,n,round_rear):
    f=[tuple(p) for p in arc(c/2-r,0,r,90,-180,n)]; b=[tuple(p) for p in arc(-c/2+r,0,r,270,-180,n)] if round_rear else [(-c/2,-r),(-c/2,r)]; return f,b
ang=np.array([0,1.,3,6,10,15,20,30]); r=.125; print('angle',row(ang))
for g,z1 in ((1.5,100+100j),(3.,300+0j),(3.,1e-3+0j)):
    for rr in (True,False):
        f,b=shape(r,24,rr); ex=geo2([(f,z1),([f[-1]]+b+[f[0]],1e-3+0j)],g,ang); f,b=shape(r,6,rr); t=extruded(orient(f+b),2.); m=t.mean(1)/INCH; s=np.where(m[:,0]>c/2-r,1,2)
        o,w=(db(field(MeshBody(MeshShape(t,skin=s),bounces=1),looks2(ang),g,q,impedance=np.array([[z1/376.73],[1e-3/376.73+0j]]))[:,0,:2],2.)-ex for q in (False,True))
        print(f'{g} GHz front {z1} ohm rear {"round " if rr else "square"} exact VV {row(ex[:,0])} | before {drow(o[:,0])} | after {drow(w[:,0])} || HH before {drow(o[:,1])} | after {drow(w[:,1])}',flush=True)
