"""Refine only the span on the three-row, reversed-wall drawing."""
import sys,inspect
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
R9=HERE.parents[1]/'PO_REVIEW_9/R2'
sys.path.insert(0,str(R9))
import run
from run import long,solve,prepare
from geometry import band
g=long.g
old=long.original_exterior
source=inspect.getsource(old)
def customize(count):
    # Reuse the archived panel generator with one prescribed span count.
    marker='count=max(2,round(span*n/12))'
    assert source.count(marker)==1
    src=source.replace(marker,f'count={count}')
    env={}
    exec(src,vars(g),env)
    run.base=env['exterior']

def get(count,rev):
    customize(count)
    return band(3,'reverse' if rev else 'wall')

if __name__=='__main__':
    n=int(sys.argv[2])
    if sys.argv[3]=='mesh':
        for rev in [False,True]:
            d=get(n,rev)
            t=d['triangles']
            with np.load(R9/'wall/mesh.npz') as q:
                np.testing.assert_array_equal(d['xyz'],q['xyz'])
                np.testing.assert_array_equal(t[~d['fin']],q['triangles'][~q['fin']])
            print(n,rev,len(t),d['rows'],np.max(np.linalg.norm(t-np.roll(t,1,axis=1),axis=2))*1e3)
            if n==9:
                if rev:
                    with np.load(R9/'surfaces.npz') as q:np.testing.assert_array_equal(t,q['s3_reverse'])
                else:
                    with np.load(R9/'wall/mesh.npz') as q:np.testing.assert_array_equal(t,q['triangles'])
            if n==18:
                np.savez_compressed(HERE/f"mesh_{int(rev)}.npz",**d)
    else:
        rev=int(sys.argv[3])
        assert n==18 and rev in (0,1)
        customize(n)
        prepare(3,'reverse' if rev else 'wall')
        solve.HERE=HERE
        solve.run(6,16,f'fin_{rev}')
