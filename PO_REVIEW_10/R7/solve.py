"""Cross-check of the 10 GHz result using an unchanged mesh for the bare hull."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9/R1'))
import whole
whole.library(sys.argv[1])
radial=int(sys.argv[2])
assert radial in (15,20)
out=whole.calc(20,96,10,'full',(2,4,6),radial=radial)
np.savez_compressed(HERE/f'span_{radial}.npz',**out)
