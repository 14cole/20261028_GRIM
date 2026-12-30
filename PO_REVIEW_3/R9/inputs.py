from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"R2"))
import regressions as r
from regressions import m,np
from prepare import align,planar


def get(case):
    if case=="example":
        t = r.read_surface_blocks(str(r.ROOT/"GRIM_Backend/po/example/rocket.exo"))[0]*.0254
        az = np.array([0.,3,12,30,45,60,81,89,90,144,222,265,270,310])
        el = 60.
    else:
        t = r.fixture(int(case))[0]
        az = np.array([0.,11.,37.,62.,79.5,90.,103.,131.,161.,178.,213.,258.,270.,308.])
        el = 13. if case=="39" else 29.
    return t,az,el


def rotate(t,degrees):
    return t @ r.Rotation.from_euler("z",degrees,degrees=True).as_matrix().T


if __name__=="__main__":
    for case in ["39","example","21","56"]:
        t,az,el = get(case)
        a,x,_=align(t,az)
        b,y,_=align(rotate(t,33.),az+33)
        print("turn",case,len(t),np.max(abs(a-b)),np.max(abs(x-y)))
        if case!="39":
            flip,num = r.flip_diagonals(t)
            p,i = planar(t)
            q,j = planar(flip)
            print("diagonals",num,i,j,np.sum(np.any(p!=q,axis=(1,2))))
