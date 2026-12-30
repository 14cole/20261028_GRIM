"""Lossless storage of both results. XOR the C bits with the archived original."""
import os
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent

def read(suite):
    with np.load(HERE/f'{suite}_original.npz') as base,np.load(HERE/f'{suite}_xor.npz') as diff:
        for name in diff.files:
            x=np.ascontiguousarray(base[name])
            y=(x.view(np.uint64)^diff[name]).view(np.complex128)
            yield name,base['az'],base['el'],base['GHz'],x,y

def package(suite):
    with np.load(HERE/f'{suite}_original.npz') as x,np.load(Path(os.environ['TMPDIR'])/f'{suite}_native.npz') as y:
        for g in ('az','el','GHz'):np.testing.assert_array_equal(x[g],y[g])
        assert set(x.files)==set(y.files)
        packed={}
        for k in x.files:
            if k in ('az','el','GHz'):continue
            assert x[k].dtype==y[k].dtype==np.complex128
            packed[k]=np.ascontiguousarray(x[k]).view(np.uint64)^np.ascontiguousarray(y[k]).view(np.uint64)
        np.savez_compressed(HERE/f'{suite}_xor.npz',**packed)
        for name,az,el,f,a,b in read(suite):
            assert np.array_equal(b.view(np.uint64),np.ascontiguousarray(y[name]).view(np.uint64))
if __name__=='__main__':
    for suite in ('fins','vehicles'):package(suite)
