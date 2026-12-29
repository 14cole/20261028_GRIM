"""odd.py TREE: odd meshes: exceptions, NaN, warnings; and how far the rule moves the level"""
import warnings
from shapes17 import *
warnings.simplefilter('error'); np.seterr(all='raise',under='ignore')
import traceback
box=load(R/'UPD-212/rounded_block.py')['block']; rng=np.random.default_rng(0)
az,el=np.meshgrid(np.arange(0,360,15.),[-35.,0.,20.,70.],indexing='ij'); az,el=np.radians(az.ravel()),np.radians(el.ravel()); L=np.stack([np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el)],1)
def tjoint(t,k=40,seed=1):
    """split k triangles on one side only: their neighbours keep the long side"""
    r=np.random.default_rng(seed); t=[np.array(x) for x in t]; 
    for i in r.choice(len(t),k,replace=False):
        a,b,c=t[i]; m=(a+b)/2; t[i]=np.array([a,m,c]); t.append(np.array([m,b,c]))
    return np.array(t)
B0=box((4,3,1.),.125,6); P=extruded(plate(12,.5,12),.3)
one=np.array([[(0,0,0),(1,0,0),(0,1,0)]],float)*.1
def sheetwing(hem=0.):       # open sheet, chord x, span y
    x=np.linspace(0,.3,7); y=np.linspace(0,.4,9); q=[]
    for i in range(6):
        for j in range(8):
            a,b,c,d=(x[i],y[j],0),(x[i+1],y[j],0),(x[i+1],y[j+1],0),(x[i],y[j+1],0); q+=[(a,b,c),(a,c,d)]
    q=np.array(q,float)
    if hem:       # the front edge x=.3 is rolled over with a small radius into a short flange below
        th=np.linspace(90,-90,7); pts=[(.3+hem*math.cos(math.radians(a)),hem*math.sin(math.radians(a))-hem) for a in th]+[(.27,-2*hem)]
        for (p,r),(s,u) in zip(pts,pts[1:]):
            for j in range(8):
                a,b,c,d=(p,y[j],r),(s,y[j],u),(s,y[j+1],u),(p,y[j+1],r); q=np.concatenate([q,np.array([(a,b,c),(a,c,d)],float)])
    return q
def halftube(r,l,n,m=6):
    a=np.linspace(0,np.pi,n+1); z=np.linspace(0,l,m+1); q=[]
    for i in range(n):
        for j in range(m):
            p=[(r*math.cos(a[i+u]),r*math.sin(a[i+u]),z[j+v]) for u,v in ((0,0),(1,0),(1,1),(0,1))]; q+=[(p[0],p[1],p[2]),(p[0],p[2],p[3])]
    return np.array(q,float)
swap=B0.copy(); swap[100]=swap[100][::-1]
noisy=B0+rng.normal(0,2e-5,B0.shape)*0; 
cracks=B0+rng.normal(0,1e-7,B0.shape)
CASES={'one triangle':one,'two triangles bent':np.array([[(0,0,0),(1,0,0),(0,1,0)],[(1,0,0),(0,0,0),(0,-.9,-.4)]],float)*.1,'tetrahedron':np.array([[(0,0,0),(0,1,0),(1,0,0)],[(0,0,0),(1,0,0),(0,0,1)],[(0,0,0),(0,0,1),(0,1,0)],[(1,0,0),(0,1,0),(0,0,1)]],float)*.1,
 'block':B0,'block, one turned':swap,'block, doubled':np.r_[B0,B0],'block, 30 doubled':np.r_[B0,B0[:30]],'block, one missing':np.delete(B0,77,0),'block, 100 missing':B0[rng.permutation(len(B0))[100:]],
 'block, T-joints':tjoint(B0),'block, points shaken 1e-7':cracks,'block, slivers':np.r_[B0,np.stack([B0[:50,0],B0[:50,1],(B0[:50,0]+B0[:50,1])/2],1)],
 'plate':P,'plate T-joints':tjoint(P,20),'sheet':sheetwing(),'sheet with hem':sheetwing(.003),'half tube':halftube(.005,.4,8),'half tube, wide':halftube(.05,.4,24),
 'three sheets on one side':np.concatenate([sheetwing(),sheetwing()@np.array([[1,0,0],[0,1,0],[0,0,1.]])*np.array([-1,1,1]),sheetwing()[:,:,[2,1,0]]]),
 'tiny sphere':turned([(max(a,0.),b) for a,b in arc(0,0,.05,90,-180,8)],16),'two blocks touching':np.r_[B0,B0+[4*INCH,0,0]],'two blocks overlapping':np.r_[B0,B0+[2*INCH,.7*INCH,.3*INCH]],
 'random triangles':rng.normal(0,.1,(200,3,3)),'random soup, shared points':(lambda p:p[np.array([rng.choice(40,3,replace=False) for _ in range(200)])])(rng.normal(0,.1,(40,3)))}
G=[.3,1,3,6,10.]
for name,t in CASES.items():
    t0=time.time()
    try:
        o,n=(field(t,L,G,r) for r in (False,True)); bad=~np.isfinite(n).all()
        O,N=db(o[...,:2]),db(n[...,:2]); some=O>O.max(axis=0)-20; d=np.where(some,np.abs(N-O),0)
        print(f'{name:28s} {len(t):5d} tri {time.time()-t0:5.1f} s {"NaN! " if bad else ""}largest change within 20 dB: '+' '.join(f'{g:g} GHz {d[:,f].max():.1f}' for f,g in enumerate(G)),flush=True)
    except Exception as e:
        print(f'{name:28s} {len(t):5d} tri EXCEPTION {type(e).__name__}: {e}'); tb=traceback.extract_tb(e.__traceback__)[-1]; print('     ',tb.filename.split('/')[-1],tb.lineno,tb.line)
        try: 
            field(t,L,G,False); print('      not without the rule')
        except Exception as e2: print('      also without the rule:',type(e2).__name__,e2)
