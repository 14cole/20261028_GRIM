"""Change one integration order at a time on a fixed bare 96-sided conductor."""
import sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9/R1'))
import whole

def run(path,n,rule,name='shell',modes=None):
    whole.library(path)
    M=96
    shell,ix,*_=whole.make(n,M)
    az=np.arange(0,90,5)
    el=np.array([-60,0,60])
    d,e=whole.looks(az,el)
    r=tuple(map(int,rule))
    q=whole.run(shell,ix,2*np.pi*10/.299792458,r,d,e)
    for k in ('amp','bare'):
        q[k]=np.tile(q[k].reshape(18,3,2),(4,1,1))
    if modes is not None:
        q['modal']=np.array(modes).reshape(96,18,3,2)
        np.testing.assert_allclose(q['modal'].sum(0),q['amp'][:18],atol=1e-12)
    np.savez_compressed(HERE/f'{name}_{n}_{rule}.npz',**q,az=np.arange(0,360,5),el=el,GHz=10,M=M,n=n,
                        meridian=shell.shape[1],shell=shell[0],first=ix[0])
if __name__=='__main__':
    run(sys.argv[1],int(sys.argv[2]),sys.argv[3])
