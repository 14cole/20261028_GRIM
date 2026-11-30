"""Compare native block implementations with the same production sample geometry and tables."""
import hashlib,json,os,sys,time,ctypes
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
src=Path(os.environ['GRIM_ROOT'])
sys.path.insert(0,str(src/'tools/GHOST'))
from ghost_backend.twod.assembly.native import far
shipping=far._dll()
def install(name):
    lib=shipping if name=='shipping' else ctypes.CDLL(str(ROOT/'build'/(name+'.so')))
    far._dll=lambda:lib
    for f in [far.library, far.tile_library, far.scatter_library]:f.cache_clear()
def micro():
    from ghost_backend.twod.assembly.kernels import KernelTable
    from numpy.polynomial.legendre import leggauss,legvander
    rng=np.random.default_rng(91120)
    rows=[]
    for q,width,mirrored,k in [(2,2,False,14+0j),(4,3,True,71-2j),(6,4,True,155-12j),(8,4,True,112-6j),(9,4,True,149-7j)]:
        n=84
        qo,wo=leggauss(q)
        angle=np.linspace(0,2*np.pi,n+1)
        curves=[]
        for z in [0,1]:
            x=1e-1*np.column_stack((np.cos(angle)+.14*np.sin(3*angle+.05*z),.7*np.sin(angle)+.12*np.cos(2*angle-.3*z)))
            x += [z*.25,z*.01]
            diff=np.diff(x,axis=0);normal=diff[:,::-1]*[1,-1];normal/=np.linalg.norm(normal,axis=1)[:,None]
            curves.append(((x[:-1,None]+x[1:,None])/2+diff[:,None]*qo[None,:,None]/2,normal))
        table=KernelTable(k, .6)
        mask=rng.uniform(size=(n,n))>.17
        args=(table,k,curves[0][0],curves[1][0],wo,legvander(qo,width-1),curves[0][1],curves[1][1],mask,True,True,True,mirrored)
        assert table.native_checked
        install('shipping');ref=far.far_block(*args)
        assert ref is not None
        for i in range(9):
            for name in rng.permutation(['shipping','base','joint','v3','jointv3','unroll','unrollv3','local','localjoint']):
                install(name)
                t=time.process_time()
                out=far.far_block(*args)
                cpu=time.process_time()-t
                exact=all(np.array_equal(a,b) for a,b in zip(ref,out))
                rows.append(dict(q=q,width=width,variant=str(name),round=i,cpu=cpu,exact=exact))
                assert exact, (q,width,name)
    (ROOT/'results/micro.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':micro()
