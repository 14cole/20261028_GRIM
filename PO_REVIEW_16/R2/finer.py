"""Hold the geometry, incident field and shell reduction fixed. Vary band quadrature only."""
import ctypes as ct
import itertools
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
R15=HERE.parents[1]/'PO_REVIEW_15/R1'

def far_rule():
    def group(a,b,c,w):
        return [(*p,w) for p in sorted(set(itertools.permutations((a,b,c))))]
    # Same degree-six rule as Round 8 R2.
    q=np.array(group(.249286745170910,.249286745170910,.501426509658180,.116786275726379)+
               group(.063089014491502,.063089014491502,.873821971016996,.050844906370207)+
               group(.310352451033785,.636502499121399,.053145049844816,.082851075618374))
    assert q.shape==(12,4) and abs(q[:,3].sum()-1)<1.e-12
    return q

def main():
    sys.path.insert(0,str(R15))
    import trial,flux
    ds=trial.ds
    old=ds.orbit
    def orbit(p,nt,n,ie,f0,nf,g0,ng,h0,nh,k,z,perm,count):
        assert (nf,ng,nh)==(7,25,144)
        assert (nt,n,count)==(13104,19752,4938)
        t=np.ctypeslib.as_array(ct.cast(p,ct.POINTER(ct.c_double)),shape=(nt,3,3))
        q=[far_rule(),ds.fw.quad(6),ds.fw.quad(16)]
        assert all(a.dtype==np.float64 and a.flags.c_contiguous for a in q)
        assert [a.shape for a in q]==[(12,4),(36,4),(256,4)]
        def read(v,m):
            return np.ctypeslib.as_array(ct.cast(v,ct.POINTER(ct.c_double)),shape=(m,4))
        np.savez_compressed(HERE/'mesh.npz',t=t,k=k,base_far=read(f0,nf),base_near=read(g0,ng),
                            base_hi=read(h0,nh),far=q[0],near=q[1],hi=q[2])
        print('matrix only',nt,n,k,[len(a) for a in q],flush=True)
        args=[b for a in q for b in (a.ctypes.data,len(a))]
        return old(p,nt,n,ie,*args,k,z,perm,count)
    ds.orbit=orbit
    trial.HERE=HERE
    def solve(*args):
        import project
        return project.evaluate(*args)
    base=flux.solve
    flux.standard_solve=base
    flux.solve=solve
    trial.execute('S')

if __name__=='__main__':main()
