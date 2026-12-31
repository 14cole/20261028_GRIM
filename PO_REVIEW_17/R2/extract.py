"""Rebuild each triangulation and sector map without assembling the band."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'PO_REVIEW_16'
sys.path.insert(0,str(OLD/'R1'))
import assemble
from assemble import run,ds
from cross import old_band

def rebuild(work,case):
    def record(n,*args,**kwargs):
        t,ed,_,N=old_band('full',n,1,False,False)
        assert t.shape==(13104,3,3) and N==19752
        U=ds.s.transformation(t,ed,N)
        with np.load(OLD/'R5'/(case+'.npz')) as prev:
            np.testing.assert_array_equal(prev['ed'],ed)
        with np.load(OLD/'R2/mesh.npz') as old:
            rules={k:old[k] for k in old.files if k!='t'}
        mesh=HERE/case/'mesh.npz'
        if mesh.exists():
            with np.load(mesh) as prior:
                np.testing.assert_array_equal(t,prior['t'])
                for k,v in rules.items():np.testing.assert_array_equal(v,prior[k])
        else:np.savez_compressed(mesh,t=t,**rules)
        for u in U:
            assert u.shape==(N,N//4)
            np.testing.assert_array_equal(u.indptr,np.arange(N+1))
        np.savez_compressed(HERE/case/'sectors.npz',values=[u.data for u in U],columns=[u.indices for u in U])
        print(case,'triangles',len(t),'sector rows',N//4,flush=True)
        raise SystemExit()
    run.solve.fixed.compress.run=record
    assemble.build(work,case)
if __name__=='__main__':rebuild(Path(sys.argv[1]).resolve(),sys.argv[2])
