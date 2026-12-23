"""Matched four-way ablation in fresh processes. Reverse order on repeat two."""
import sys,os
from panel import primary,linear
from runner import one
i,width=map(int,sys.argv[1:3])
for j,k in enumerate(primary+linear):
    if j%width!=i:continue
    arms=['stock','rc','wave','poly'] if k in primary else ['stock','rc']
    for rep in range(2 if k in primary else 3):
        a=j%len(arms)
        order=arms[a:]+arms[:a]
        for arm in (order[::-1] if (rep+j//len(arms))%2 else order):
            one('time',k,0,arm,rep,policy='compressed',threads=1,gb=3)
