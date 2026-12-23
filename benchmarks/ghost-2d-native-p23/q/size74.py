import sys
from runner import one
import fcntl
lock=open("logs/scale"+sys.argv[1]+".lock","a")
fcntl.flock(lock,fcntl.LOCK_EX)
# Larger controls for transfer. Compressed vs compressed here.
for j,k in enumerate(['big2_magnet','big3_fin','big1_insert','big3_loose']):
    if j%2!=int(sys.argv[1]):continue
    order=['rc','stock'] if j%2 else ['stock','rc']
    for rep in range(2):
        for arm in (order if not rep else order[::-1]):
            one('scale',k,0,arm,rep,policy='compressed',threads=1,gb=3)
