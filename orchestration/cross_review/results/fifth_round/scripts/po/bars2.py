import sys; a=list(sys.argv); sys.argv=[a[0],a[1],'0','0']
from sect import *
ang=np.r_[0,1,2,3,5,7,np.arange(10,91,10.)]
def bar(a,b,r,n): return orient(fillet([(-a/2,-b/2),(a/2,-b/2),(a/2,b/2),(-a/2,b/2)],[r]*4,[n]*4))
g=3.; wl=11.80285/g; print('angle from the plane of the strip',row(ang))
for a,b,r in ((.15,.15,.02),(.15,.1,.04),(.2,.03,.015),(.3,.03,.015),(.6,.03,.015),(1.,.03,.015),(2.,.03,.015)):
    ex=exact2(bar(a*wl,b*wl,r*wl,10),g,ang); 
    for k,pol in ((0,'VV'),(1,'HH')):
        print(f'{a}x{b} r{r} {pol} exact      ',row(ex[:,k]))
        for n in (1,6,12):
            p=bar(a*wl,b*wl,r*wl,n) if n>1 else bar(a*wl,b*wl,0,1); B=MeshBody(MeshShape(extruded(p,2.)),bounces=1); o,w=(db(field(B,looks2(ang),g,q)[:,0,:2],2.) for q in (False,True))
            if n>1: print(f'                 {n:2d} st old     ',drow((o-ex)[:,k]))
            print(f'                 {n:2d} st {"new" if n>1 else "sharp drawn"} ',drow((w-ex)[:,k]))
