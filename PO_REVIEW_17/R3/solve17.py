"""The standard 16-cell reference at two additional frequencies."""
from pathlib import Path
from unittest.mock import patch
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
R15=ROOT/'PO_REVIEW_15'
sys.path.insert(0,str(R15/'R2'))
import model,connected
FREQ={'low':9999.9,'high':10000.1,'mid':10000.0}

def execute(work,task,tag):
    # Reuse the 'standard' variant so every auxiliary probe is also retained.
    name='standard'
    case,center,rule,span=model.sets[name]
    assert case=='A' and center==10000. and rule==(2,4,6) and span==16
    mhz=FREQ[tag]
    product=work/'built.npz'
    with patch.dict(model.sets,{name:(case,mhz,rule,span)}):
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
                # Components in the rotating local frame for all four arms.
                store['left_E']=left[[0,2],:,:-66].copy()
                return value
            def redirect(dest,**data):
                assert dest==R15/'R5/standard.npz'
                assert data['MHz']==mhz and data['root_edges']==264
                data['name']=tag
                write(HERE/(tag+'.npz'),**data,**store)
            with patch.object(connected,'constrain',constrain),patch.object(np,'savez_compressed',redirect):
                connected.run(work,name)
if __name__=='__main__':execute(Path(sys.argv[1]),*sys.argv[2:])
