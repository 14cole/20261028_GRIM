"""Fixed-seam, high-order Galerkin runs on the Round 7 body."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
R7=HERE.parents[1]/'PO_REVIEW_7'
sys.path.insert(0,str(R7/'R5'))
import fixed
import direct_sector as ds

def prepare(n,case):
    # Move the indexing cut off edges lying on the nominal 57 degree ray.
    # The coordinate frame, geometry and look directions remain unchanged.
    import inspect
    src=inspect.getsource(ds.fundamental)
    if n==7:src=src.replace("deg2rad(33)","deg2rad(33.137)")
    if case=='finer':
        # Symmetric 12 point degree-six triangle rule for the far block.
        import itertools
        def entries(u,v,w,weight):
            return [[*t,weight] for t in sorted(set(itertools.permutations((u,v,w))))]
        q=np.array(entries(.249286745170910,.249286745170910,.501426509658180,.116786275726379)+
                   entries(.063089014491502,.063089014491502,.873821971016996,.050844906370207)+
                   entries(.310352451033785,.636502499121399,.053145049844816,.082851075618374))
        assert q.shape==(12,4) and abs(q[:,3].sum()-1)<1e-12
        ds.q12=q
        src=src.replace('fw.q7,fw.quad(5),fw.quad(12)','q12,fw.quad(6),fw.quad(14)').replace(
            'fw.quad(5) if accurate','fw.quad(6) if accurate')
    exec(src,vars(ds))

def run(n,p,case):
    prepare(n,case)
    fixed.HERE=HERE
    original=fixed.compress.run
    def solve(*args,**kw):
        kw.update(accurate=True,flip=case=='reverse')
        return original(*args,**kw)
    fixed.compress.run=solve
    fixed.solve(n,10,p,case)
if __name__=='__main__':run(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
