"""Independent refined 10 GHz quadrilateral meshes for drawings A and C."""
import sys,time,inspect
from pathlib import Path
from unittest.mock import patch
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'PO_REVIEW_15/R2'))
import model,connected,interior
from model import mesh,geometry,whole,stream,elapsed
from scipy.fft import fft
M=192
N=40
S=16
T=56
RULE=(2,4,6)
K0=2*np.pi*10000/299.792458
def draw(case):
    assert case in ('A','C')
    base=mesh.profile
    def fixed(n,compact=False):
        assert not compact and n==N
        line,lo=base(n)
        forward,_=base(T)
        return np.vstack([line[line[:,1]<=.254],forward[forward[:,1]>.254]]),lo
    gen=mesh.make
    if case=='C':
        s=inspect.getsource(mesh.make)
        old='(12.,.018,.004,.022,0.,.005)'
        assert s.count(old)==1
        local={}
        exec(s.replace(old,'(12.,.020,.006,.030,-.001,.0045)'),vars(mesh),local)
        gen=local['make']
    with patch.object(mesh,'profile',fixed):v=gen(N,M,radial=S)
    v[-1].update(compact=False)
    return v
def wall(out):
    whole.library(out/'enhanced')
    start=time.process_time(),time.perf_counter()
    p,i,a,j,t,meta=draw('A')
    print(meta,flush=True)
    h=2*p.shape[1]-1
    with (out/'wall').open('w+b') as f:
        env=vars(stream).copy()
        env['M']=M
        src=inspect.getsource(stream.build_wall)
        assert src.count('range(49)')==1
        exec(src.replace('range(49)','range(M//2+1)'),env)
        env['build_wall'](f,p,i,K0,h,RULE,40)
        disk=f.seek(0,2)
    assert disk==(M//2+1)*16*h*h
    cost=elapsed(*start)
    np.savez(out/'wall_info.npz',h=h,disk=disk,cost=cost)
    print('wall',cost,disk,flush=True)
if __name__=='__main__':wall(Path(sys.argv[1]))
