"""Balanced rerun on pinned CPUs, after other jobs exit."""
from runner import one
from panel import primary
import sys
cases=[primary[i]for i in (0,3,4,7,8,11,12,15)]
for j,k in enumerate(cases):
    if j%4!=int(sys.argv[1]):continue
    order=['stock','rc'] if not (j+j//4)%2 else ['rc','stock']
    for rep in range(4):
        for a in (order if rep%2==0 else order[::-1]):
            one('controlled',k,0,a,rep,policy='dense',threads=1,gb=3)
