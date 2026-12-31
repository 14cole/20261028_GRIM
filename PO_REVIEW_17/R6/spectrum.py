"""Full singular values in the invariant sector without inverse iteration."""
import sys,time,resource
from pathlib import Path
from scipy.linalg import svdvals
from current17 import P,TAGS,read,basis,np

def run(work,tag):
    cpu,wall=time.process_time(),time.perf_counter()
    z,U=read(work)
    assert z['GHz']==TAGS[tag]
    E,maps,_=basis(z,'T')
    H=U[0]
    Z=np.load(work/'Z0.npy',mmap_mode='r')
    out=dict(GHz=z['GHz'])
    for g in (['8','8c','12'] if tag=='center' else ['8']):
        M,keep=maps[g]
        # Retain a complete four-copy orbit iff its coordinates are free.
        count=np.asarray(abs(H).T@keep.astype(float))
        assert np.all((count==0)|(count==2))
        Q=H.conj().T@(E@(M@H[:,count>0]))
        assert 4*Q.shape[1]==keep.sum()
        # Multiply the test side first, independently of the solve path.
        A=np.asfortranarray((Q.T@(Q.conj().T@Z).T).T)
        s=svdvals(A,overwrite_a=True)
        assert np.all(np.diff(s)<=0) and s[-1]>0
        out['T'+g]=s
        print(tag,g,len(s),s[-1],s[-2]/s[-1],flush=True)
        del A
    out['cost']=[time.process_time()-cpu,time.perf_counter()-wall,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    np.savez_compressed(P/(tag+'_spectrum.npz'),**out)
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2])
