"""Check that the native shared-panel path also preserves dense results."""
from runner import one
from panel import primary
import sys
cases=[primary[i]for i in (0,3,4,7,8,11,12,15)]
for j,k in enumerate(cases):
    if j%2!=int(sys.argv[1]):continue
    order=['stock','rc'] if not j%2 else ['rc','stock']
    for rep in range(2):
        for a in (order if rep==0 else order[::-1]):
            one('dense',k,0,a,rep,policy='dense',threads=1,gb=3)
