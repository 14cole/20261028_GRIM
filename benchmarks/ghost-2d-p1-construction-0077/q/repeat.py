"""Complete two extra reversed pairs on the first two finished scale lanes."""
import sys
from cases77 import large
from runner import one
lane=int(sys.argv[1])
assert lane in (0,3)
for rep in (2,3):
    for arm in (['rc','stock'] if (lane+rep)%2 else ['stock','rc']):
        one('time',large[lane],0,arm,rep,policy='compressed',threads=1,gb=3)
