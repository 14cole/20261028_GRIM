"""Additional whole-target runs from the same source in a separate results folder."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'R1'))
import whole
whole.library(sys.argv[1])
f=int(sys.argv[2])
whole.HERE=here/('R1/refined' if f==5 else 'R5')
tag=sys.argv[3]
n,M,u,v,w=map(int,sys.argv[4:])
data=whole.calc(n,M,f,'full',(u,v,w))
whole.np.savez_compressed(whole.HERE/f'full_{f}_{tag}.npz',**data)
