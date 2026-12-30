"""Reverse all wall panels of the three-row mesh."""
import sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
if sys.argv[2]=='mesh':
    from geometry import band
    fields=band(3,'wall')
    np.savez_compressed(HERE/'mesh.npz',**fields)
elif sys.argv[2]=='solve':
    from run import prepare,solve
    prepare(3,'wall')
    solve.HERE=HERE
    solve.run(6,16,'s3_wall')
else:raise ValueError(sys.argv[2])
