"""Integrate the half-taper triangles independently of the Round 16 band rules."""
import sys
from pathlib import Path
import ctypes as ct
import numpy as np
P=Path(__file__).resolve().parent
OLD=P.parents[1]/'PO_REVIEW_16'
sys.path[:0]=[str(OLD/'R1'),str(OLD/'R2')]
import assemble,finer
from assemble import ds

def main(work,case):
    old=ds.orbit
    def orbit(p,nt,n,ie,f0,nf,g0,ng,h0,nh,k,z,perm,count):
        assert (nt,n,count)==(13104,19752,4938)
        assert (nf,ng,nh)==(7,25,144)
        t=np.ctypeslib.as_array(ct.cast(p,ct.POINTER(ct.c_double)),shape=(nt,3,3))
        q=[finer.far_rule(),ds.fw.quad(6),ds.fw.quad(16)]
        def read(v,m):
            return np.ctypeslib.as_array(ct.cast(v,ct.POINTER(ct.c_double)),shape=(m,4))
        assert [a.shape for a in q]==[(12,4),(36,4),(256,4)]
        assert all(a.dtype==np.float64 and a.flags.c_contiguous for a in q)
        np.savez_compressed(work/'mesh.npz',t=t,k=k,base_far=read(f0,nf),base_near=read(g0,ng),
                            base_hi=read(h0,nh),far=q[0],near=q[1],hi=q[2])
        print('matrix',case,nt,n,k,[len(a) for a in q],flush=True)
        return old(p,nt,n,ie,*[b for a in q for b in (a.ctypes.data,len(a))],k,z,perm,count)
    ds.orbit=orbit
    assemble.build(work,case)
if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2])
