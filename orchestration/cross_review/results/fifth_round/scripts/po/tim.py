import sys; a=sys.argv; sys.argv=[a[0],a[1],'0','0']
from sect import *
P,Rr,st=make('L',0); ang=np.arange(0,360,3.); g=4.
p=orient(fillet(P,Rr,st)); fine=orient(fillet(P,Rr,np.maximum(st,10)))
t0=time.time(); ex=exact2(fine,g,ang); t1=time.time(); print('exact',len(fine),'points %.1f s'%(t1-t0))
t=extruded(p,2.); print(len(t),'tri')
for b in (1,2,3,None):
    t1=time.time(); B=MeshBody(MeshShape(t),bounces=b); f=field(B,looks2(ang),g); print('bounces',b,'%.1f s'%(time.time()-t1),flush=True)
