"""Repeat the two additional R1 sensitivity runs on the second drawing."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'R1'))
import whole
whole.library(sys.argv[1])
k=sys.argv[2]
assert k in {'fine','az'}
M,rule=(96,(3,5,8)) if k=='fine' else (192,(2,4,6))
v=whole.calc(20,M,5,'swept',rule)
whole.np.savez_compressed(here/f'swept_5_{k}.npz',**v)
