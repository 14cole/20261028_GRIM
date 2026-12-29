"""Chamfers, thin lips, ribs in 2-D. argv: tree part"""
from lib import *
import importlib.util
src=open('a2.py').read().split("part=sys.argv[2]")[0].split('from lib import *')[1]; exec(src)
part=sys.argv[2]; ang=np.arange(0,181,1.); t0=time.time(); G=(1.5,3,6)
if part=='lip':   # a U: duct with thin walls, open to +x: outer 2 in high, 4 in deep, walls t
    for t in (.04,.08,.12):
        def duct(n):
            h,L=1.,4.; r=t/2-1e-5; p=[(-L/2,h),(L/2,h),(L/2,h-t),(-L/2+t,h-t),(-L/2+t,-h+t),(L/2,-h+t),(L/2,-h),(-L/2,-h)]
            return rounded(p,[0,r,r,0,0,r,r,0],n) if n else np.array(p)
        compare2(f'duct, lip {t} in, cut square',duct(0),G,ang); compare2(f'duct, lip {t} in, 6 steps',duct(3),G,ang); compare2(f'duct, lip {t} in, 12 steps',duct(6),G,ang)
if part=='rib':   # rib on a slab, sharp foot
    for t,h in ((.08,.25),(.08,.5),(.08,1.),(.25,.5)):
        p=[(-3,0),(-t/2,0),(-t/2,h),(t/2,h),(t/2,0),(3,0),(2.5,-.5),(-2.5,-.5)]; r=t/2-1e-5
        compare2(f'rib {t}x{h} in cut square',np.array(p),G,ang); compare2(f'rib {t}x{h} in 12 steps',rounded(p,[0,0,r,r,0,0,0,0],6),G,ang)
if part=='chamfer':
    for c in (.03,.06,.125,.25):
        p=[(-3,1),(3,1),(3,-1),(-3,-1)]
        def cham(c): 
            out=[]
            for x,y in p: out+= [(x,y-np.sign(y)*c),(x-np.sign(x)*c,y)] if x*y<0 else [(x-np.sign(x)*c,y),(x,y-np.sign(y)*c)]
            return np.array(out)
        compare2(f'block 6x2 in, 45 deg chamfer {c}',cham(c),(1.5,3,6,10),ang[:91])
if part=='band':  # doubler: a plate step up and down
    for h,r in ((.04,.02),(.0625,.03),(.125,.06)):
        w=3.; p=[(-6,-.25),(-5,0),(-w/2,0),(-w/2,h),(w/2,h),(w/2,0),(5,0),(6,-.25),(5,-.5),(-5,-.5)]
        compare2(f'doubler {h} in sharp',np.array(p),G,ang); compare2(f'doubler {h} in rounded {r}',rounded(p,[0,0,0,r,r,0,0,0,0,0],6),G,ang)
print(f'{time.time()-t0:.0f} s')
