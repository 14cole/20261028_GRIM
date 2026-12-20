"""Compile the new near module using only the build machinery of a scratch tree."""
import sys
from pathlib import Path
tree=Path(sys.argv[1]).resolve()
native=tree/'ghost_backend'/'twod'/'assembly'/'native'
sys.path.insert(0,str(native))
import build
if not {'ghost_near_p1_fixed','ghost_near_p1_nodes','ghost_near_p1_weight'}.issubset(build.REQUIRED_SYMBOLS['near']):
    raise ValueError('Candidate exports missing')
output=build.build_one(native,'near')
print('verified',output.name)
