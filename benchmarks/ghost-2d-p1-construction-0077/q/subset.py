"""Three-way ablation. The research alias wave means the AVX-512 branch is disabled."""
import sys
from cases77 import panel
from runner import one
lane=int(sys.argv[1])
for i,key in enumerate(panel[::2][lane::4]):
    labs=['rc','wave','stock']
    start=(lane+i)%3
    arms=labs[start:]+labs[:start]
    for rep,order in enumerate([arms,arms[::-1]]):
        for arm in order:one('variants',key,0,arm,rep,policy='compressed',threads=1,gb=3)
