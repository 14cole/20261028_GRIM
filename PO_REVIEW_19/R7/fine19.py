"""Additional full-conductor D7 grid. No changes to any trial solver."""
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path.insert(0,str(BASE/'R2'))
import reference19 as ref
import geometry19
from reference19 import connected,model
C=(32,24,52)
BYTES=6512401296

def dimensions():
    m=ref.geometry('D7c')
    meta=m[-1]
    assert meta['intervals']==554 and meta['panels']==59520 and meta['unknowns']==118944
    assert meta['root_edges']==264 and int(abs(m[3]).max())==3265
    assert 16*(49*1107**2+96*1107*3265)==BYTES
    return meta

def solve(folder):
    with patch.dict(ref.GRIDS,c=C),ExitStack() as stack:
        dimensions()
        raw=connected.kernel
        constrain=connected.constrain
        write=np.savez_compressed
        fields={}
        def kernel(work,p,i,k,loc,n=5,dipole=False):
            return raw(work,p,i,k,loc,{16:28,22:36}.get(n,n),dipole)
        def record(*args):
            result=constrain(*args)
            fields['left_E']=result[2][[0,2],:,:255].copy()
            return result
        def save(dest,**z):
            assert dest==model.HERE.parent/'R5/standard.npz'
            assert z['MHz']==7000 and z['disk']==BYTES and z['root_edges']==264
            z.update(name='D7c',case='D',grid='c',forward=C[2],chord=C[0],matrix_RAM=False,**fields)
            write(HERE/'D7c.npz',**z)
        stack.enter_context(patch.dict(model.sets,standard=('A',7000.,ref.RULE,C[1])))
        for target in (model,connected):
            stack.enter_context(patch.object(target,'vehicle',lambda _:ref.geometry('D7c')))
        stack.enter_context(patch.object(connected,'locations',ref.sites))
        stack.enter_context(patch.object(connected,'kernel',kernel))
        stack.enter_context(patch.object(connected,'constrain',record))
        stack.enter_context(patch.object(np,'savez_compressed',save))
        model.build(folder,'standard')
        connected.run(folder,'standard')

if __name__=='__main__':
    assert __debug__
    if len(sys.argv)==1:
        with patch.dict(ref.GRIDS,c=C):print(dimensions())
    else:
        solve(Path(sys.argv[1]))
