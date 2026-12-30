"""Vary triangle and shell densities independently, keeping both seams fixed."""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R4'))
import compress
from direct_sector import long,geo

def solve(n,f,parameter,tag):
    # Keep physical ring boundaries equal to the previous n=4 case at every n.
    # Only the two wall rows beyond the axial root interval are remapped.
    original=long.exterior
    baseline=long.profile
    high,low=geo.seams(4,1)
    def remap(j):
        p=baseline(j)
        lo=np.argmin(abs(p[:,1]-.0508))-1
        hi=np.argmin(abs(p[:,1]-.2032))+1
        p[lo]=[long.radius(low),low]
        p[hi]=[long.radius(high),high]
        return p
    def band(*args,**kwargs):
        long.profile=remap
        try:return original(*args,**kwargs)
        finally:long.profile=baseline
    geo.exterior=band
    geo.seams=lambda *_:(high,low)
    M=40 if f==10 else 24
    d=compress.run(n,f,M,refine=parameter,flip=tag=='flip',accurate=tag=='quad',
                   bare=tag=='bare',cap2=M-8)
    np.testing.assert_allclose(d['seams'],[.2159,.0381],rtol=0,atol=1e-10)
    np.savez_compressed(HERE/f'fields_{n}_{f}_{parameter}_{tag}.npz',**d)

if __name__=='__main__':
    solve(*map(int,sys.argv[2:5]),sys.argv[5] if len(sys.argv)>5 else 'std')
