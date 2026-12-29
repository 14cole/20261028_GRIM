"""A long flat plate with both sides rounded, seen across its length: round_sides.py TREE [GHZ ...]

The far side lies in the shadow of the plate. Close to the plane of the plate it is a grazing question whether the joined edge of that side is seen.
The same mesh, once as long strips and cut into 4 and 16, against GHOST's exact 2-D solution. Said is the level less the exact one, in dB.
"""
from lib import *
src=open('i1.py').read(); exec(src[src.index('def split4'):src.index('def rz')])
def plate(wide,thick,steps):
    r=thick/2; return orient(np.r_[arc(wide/2-r,0,r,90,-180,steps),arc(-wide/2+r,0,r,270,-180,steps)])
if __name__ == '__main__':
    ghzs=[float(a) for a in sys.argv[2:]] or [3.]; ang=np.array([0.,.25,.5,1,1.5,2,3,4,5,7,10,15,20,30,45,60,80])
    print('angles above the plane of the plate:',' '.join(f'{a:g}' for a in ang))
    for ghz in ghzs:
        for thick in (2.,1.,.5,.25):
            p=plate(10,thick,12); ex=exact2(p,ghz,ang); t=extruded(p); L=looks2(ang)
            print(f'== {ghz:g} GHz, 10 in wide, {thick:g} in thick, radius {thick/2*INCH*ghz/WAVE:.3f} wavelengths; exact VV '+' '.join(f'{v:5.1f}' for v in ex[:,0])+' | HH '+' '.join(f'{v:5.1f}' for v in ex[:,1]))
            for name,mesh,rule in (('main',t,False),('strips',t,True),('cut in 4',split4(t),True),('cut in 16',split4(split4(t)),True)):
                d=db(field(mesh,L,ghz,rule)[:,0,:2],2.)-ex
                print(f'   {name:10s} VV '+' '.join(f'{v:+5.1f}' for v in d[:,0])+' | HH '+' '.join(f'{v:+5.1f}' for v in d[:,1]),flush=True)
