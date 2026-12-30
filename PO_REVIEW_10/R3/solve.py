"""Complete a two by two study of axial/fin spacing and integration at 5 GHz."""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9/R1'))
import whole

if __name__=='__main__':
    whole.library(sys.argv[1])
    case=sys.argv[2]
    assert case in ('full','swept')
    tag=sys.argv[3] if len(sys.argv)>3 else 'order'
    n,rule={'order':(24,(3,5,8)), 'graded':(20,(2,4,6))}[tag]
    result=whole.calc(n,96,5,case,rule)
    np.savez_compressed(HERE/f'{case}_5_{tag}.npz',**result)
