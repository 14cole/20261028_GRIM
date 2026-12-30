"""Supply three missing bare controls for drawing B with its own wall azimuths."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9/R3'))
import bare,fast
g=fast.ds.geo
g.CASES['full']=(4,[(19+90*i,22,3,27,1.25) for i in range(4)])
g.TIP_MM=4/fast.ds.long.factor
bare.fixed.HERE=HERE
n,f=map(int,sys.argv[2:4])
assert (n,f) in [(4,3),(5,3),(5,5)]
p,M=(8,16) if n==4 else (12,24)
bare.solve(n,f,p,M,'swept')
