"""Apply the R1 reference unchanged to the second full-size drawing."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R1'))
import whole
whole.library(sys.argv[1])
tag=sys.argv[2]
n,M,f,a,b,c=map(int,sys.argv[3:])
data=whole.calc(n,M,f,'swept',(a,b,c))
whole.np.savez_compressed(HERE/f'swept_{f}_{tag}.npz',**data)
