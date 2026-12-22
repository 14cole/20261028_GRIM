"""One cold process per arm. Two disjoint timing lanes. Fixed placement and reversed order."""
import sys
sys.path.insert(0,'share')
from campaign import panel
from runner import one
from pathlib import Path
lane=int(sys.argv[1])
for mode in ['automatic','compressed']:
    for i in range(lane,16,2):
        k=panel[i]
        for rep in range(3):
            arms=['stock','native']
            if (rep+(i//2)+lane+(mode=='compressed'))%2:arms.reverse()
            for a in arms:
                one(mode,k,0,a,rep,policy=mode,gb=2)
                assert Path(f'data/{mode}/{k}/0/{a}{rep}.cost').exists()
