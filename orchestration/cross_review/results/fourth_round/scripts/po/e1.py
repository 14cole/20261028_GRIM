"""Error paths: odd meshes. Prints what comes out or the error."""
from lib import *
import traceback
L=looks3(np.array([5.,40,75,100,160]),.3)
def t(name,tri,ghz=(1.,3.,10.),**k):
    try:
        a=time.time(); tri=np.asarray(tri,float); n=field(tri,L,ghz,True,**k); o=field(tri,L,ghz,False,**k)
        d=np.abs(db(n[...,:2])-db(o[...,:2])); 
        print(f'{name:42s} ok, finite {np.isfinite(n).all()}, new-old max {d.max():.1f} dB, level {db(n[...,:2]).max():.0f} dBsm, {time.time()-a:.1f} s',flush=True)
    except Exception as e: print(f'{name:42s} {type(e).__name__}: {e}'); traceback.print_exc(limit=-2)
P=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1.]])*.1
tet=[P[[0,2,1]],P[[0,1,3]],P[[0,3,2]],P[[1,2,3]]]
t('tetrahedron 10 cm',tet); t('tetrahedron 3 mm',np.array(tet)*.03); t('one triangle',[P[[0,1,2]]])
sq=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0.]])*.2; t('flat plate, 2 triangles',[sq[[0,1,2]],sq[[0,2,3]]])
t('two separate triangles',[P[[0,1,2]],P[[0,1,2]]+[0,0,.3]])
def strip(line,span=.3,n=1): # open sheet
    p=np.asarray(line)*INCH; y=np.linspace(-span/2,span/2,n+1); out=[]
    for i in range(len(p)-1):
        for a,b in zip(y,y[1:]):
            q=[np.array([p[i,0],a,p[i,1]]),np.array([p[i+1,0],a,p[i+1,1]]),np.array([p[i+1,0],b,p[i+1,1]]),np.array([p[i,0],b,p[i,1]])]; out+=[(q[0],q[1],q[2]),(q[0],q[2],q[3])]
    return np.array(out)
half=np.r_[[[-3,.125]],arc(0,0,.125,90,-180,8),[[-3,-.125]]]
t('open sheet around a front edge',strip(half)); t('the same, triangles turned',strip(half)[:,::-1])
quarter=np.r_[[[-3,.125]],arc(0,0,.125,90,-90,6),[[.125,-3]]]; t('open sheet with a fillet',strip(quarter))
only=arc(0,0,.125,90,-90,6); t('only the fillet, open',strip(only)); t('only half round, open',strip(arc(0,0,.125,90,-180,8)))
fin=W['fin'] if 'fin' in W else None
box=load(R/'UPD-212/rounded_block.py')['block']
b=box((4,1.5,.6),1/16,3); t('rounded block',b)
t('block with degenerate triangles',np.r_[b,b[:5]*0+b[:5,:1],np.array([[b[0,0],b[0,1],(b[0,0]+b[0,1])/2]])])
t('block with triangles twice',np.r_[b,b[:40]]); t('block 1e-6 size, 1e6 GHz',b*1e-6,(1e6,3e6)); t('block 1e4 size',b*1e4,(1e-4,3e-4)); t('block at 1 MHz and 100 GHz',b,(.001,100.))
bad=b.copy(); bad[0,0]+=1e-5; t('block with a corner off by 10 um',bad)
hole=b[3:]; t('block with a hole of 3 triangles',hole)
turned_=b.copy(); turned_[::7]=turned_[::7,::-1]; t('block, every 7th triangle turned',turned_)
t('two blocks that touch',np.r_[b,b+[4*INCH,0,0]]); t('block, 3 sheets at one side',np.r_[b,strip([(-2,0),(-4,0)],.02)])
import threading
class C(Exception): pass
def stop():
    stop.n+=1
    return stop.n>40
stop.n=0
try: MeshBody(MeshShape(b),bounces=1).edges_at([1.,3.],stop); print('cancel: went on',stop.n)
except Exception as e: print('cancel:',type(e).__name__,e,stop.n)
