"""inv.py TREE GHZ: the same rounded swept wing, disk and filleted box moved, turned, mirrored, shuffled; largest change in dB within 20 dB of the peak"""
from flat import *
g=float(sys.argv[2]); rng=np.random.default_rng(5); az=np.arange(0,360,7.)
P=np.array([(0,0),(-6,0),(-7,5),(-4,5)],float)
import importlib
B={'swept wing .25 thick, round tips, 6 steps':slab(P,.125,6,None,inner=False,corner_deg=30),'disk r 6 x .5 rim 6 steps, 48 sides':turned(disk(6.,.5,.25,6),48),'section L filleted':extruded(orient([(0,0),(4,0),(4,.1),(3.97,.17),(3.9,.2),(.3,.2),(.23,.23),(.2,.3),(.2,2.9),(.17,2.97),(.1,3),(0,3)]),6.)}
L=np.concatenate([around(az,e) for e in (5,30.,60)])
def rot():
    q=rng.normal(size=4); q/=np.linalg.norm(q); w,x,y,z=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def tot(t,L,q): f=field(t,L,g,q)[:,0]; return 10*np.log10(np.maximum(4*np.pi*((np.abs(f)**2)@np.array([1,1,2.])),1e-30))   # VV+HH+2 VH: does not depend on the choice of axes
for name,t in B.items():
    out=[]
    for q in (False,True):
        a=tot(t,L,q); some=a>a.max()-20; r=[]
        for what in ('moved 1000 in','turned','mirrored','shuffled','corners rolled'):
            if what[0]=='m' and what[1]=='o': x,l=t+np.array([700,-600,400.])*INCH,L
            elif what=='turned': R=rot(); x,l=t@R.T,L@R.T
            elif what=='mirrored': x=t[:,::-1]*np.array([1,-1,1.]); l=L*np.array([1,-1,1.])
            elif what=='shuffled': x,l=t[rng.permutation(len(t))],L
            else: k=rng.integers(0,3,len(t)); x=np.stack([t[np.arange(len(t)),(k+i)%3] for i in range(3)],1); l=L
            r.append(f'{what} {np.abs(tot(x,l,q)-a)[some].max():.2f}')
        out.append(('before ' if not q else 'after ')+', '.join(r))
    print(f'{name} {len(t)} triangles {g} GHz: '+' | '.join(out),flush=True)
