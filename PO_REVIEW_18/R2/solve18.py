"""Matched whole-conductor controls for drawing C using Round 17 integration."""
from pathlib import Path
from unittest.mock import patch
import sys,inspect
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
R15=ROOT/'PO_REVIEW_15'
sys.path.insert(0,str(R15/'R2'))
import model,connected
FREQ={'low':9999.9,'high':10000.1,'center':10000.0,'S24':10000.0}

def generator():
    # Keep the original body and the same root center as drawing A.
    # Only the four tip parameters and thickness change. The first four
    # lengths use the historical .1016/.024 factor. Thickness is in meters.
    mesh=model.mesh
    s=inspect.getsource(mesh.make)
    old='(12.,.018,.004,.022,0.,.005)'
    assert s.count(old)==1
    local={}
    exec(s.replace(old,'(12.,.020,.006,.030,-.001,.0045)'),vars(mesh),local)
    return local['make']

def execute(work,task,tag):
    name='fine' if tag=='S24' else 'standard'
    case,center,rule,span=model.sets[name]
    assert case=='A' and center==10000. and rule==(2,4,6) and span==(24 if tag=='S24' else 16)
    mhz=FREQ[tag]
    product=work/'built.npz'
    with patch.object(model.mesh,'make',generator()),patch.dict(model.sets,{name:(case,mhz,rule,span)}):
        if task=='build':
            model.build(work,name)
            np.save(work/'freq.npy',mhz)
        else:
            assert task=='solve' and product.is_file() and np.load(work/'freq.npy')==mhz
            keep=connected.constrain
            write=np.savez_compressed
            store={}
            def constrain(*args):
                value=keep(*args)
                amp,energy,left,fitdiag=value
                store['left_E']=left[[0,2],:,:-66].copy()
                return value
            def redirect(dest,**data):
                assert dest==R15/'R5'/(name+'.npz')
                assert data['MHz']==mhz and data['root_edges']==264
                data.update(name=tag,case='C')
                write(HERE/(tag+'.npz'),**data,**store)
            with patch.object(connected,'constrain',constrain),patch.object(np,'savez_compressed',redirect):
                connected.run(work,name)
if __name__=='__main__':execute(Path(sys.argv[1]),*sys.argv[2:])
