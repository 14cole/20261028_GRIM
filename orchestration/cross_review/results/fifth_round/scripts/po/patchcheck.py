"""patchcheck.py TREE: does the in-memory change of _join (clear over every point of the way) alter anything else? and does it make a thin fin independent of the size of the mesh?"""
from flat import *
from patched import *
import importlib.util
q=importlib.util.spec_from_file_location('rb',__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),*'../../../../../reviews/UPD-212/rounded_block.py'.split('/'))); rb=importlib.util.module_from_spec(q); q.loader.exec_module(rb)
P=np.array([(0,0),(-6,0),(-7,5),(-4,5)],float); az=np.arange(0,360,7.); L=np.concatenate([around(az,e) for e in (0,5,30.,60)])
B={'swept wing .25 thick 6 steps':slab(P,.125,6,None,inner=False,corner_deg=30),'swept wing .06 thick 6 steps':slab(P,.03,6,None,inner=False,corner_deg=45),'disk r 6 x .5':turned(disk(6.,.5,.25,6),48),'block 5x4x3 r .1, 6 steps':rb.block((5,4,3),.1,6,3),'L filleted':extruded(orient([(0,0),(4,0),(4,.1),(3.97,.17),(3.9,.2),(.3,.2),(.23,.23),(.2,.3),(.2,2.9),(.17,2.97),(.1,3),(0,3)]),6.)}
for name,t in B.items():
    for g in (1.5,3.,8.):
        a=lev(t,L,g)[:,0]
        with fix(): b=lev(t,L,g)[:,0]
        s=a>a.max(0)-20; print(f'{name:30s} {g:g} GHz largest change by the patch within 20 dB of the peak {np.abs(a-b)[s].max():.3f}, anywhere {np.abs(a-b).max():.3f}',flush=True)
t=B['swept wing .06 thick 6 steps']; tet=np.array([[(0,0,0),(0,1,0),(1,0,0)],[(0,0,0),(1,0,0),(0,0,1)],[(0,0,0),(0,0,1),(0,1,0)],[(1,0,0),(0,1,0),(0,0,1)]],float)*.05*INCH+np.array([-3*INCH,240*INCH,0]); both=np.r_[t,tet]
for el in (3.,10.):
    l=around(np.array([-90.,-60,0,60,90]),el); f=lambda x: db((field(x,l,3.)-(field(tet,l,3.) if len(x)>len(t) else 0))[:,0,:2]); a,b=f(t),f(both)
    with fix(): c=f(both)
    print('fin .06 in el',el,'VV alone',row(a[:,0]),'| in a 240 in mesh',row(b[:,0]),'| the same, patched',row(c[:,0]))
