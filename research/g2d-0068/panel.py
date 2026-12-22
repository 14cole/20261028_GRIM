"""Paired process timing in alternating order. Client time includes imports and exit."""
import sys
sys.path.insert(0,'share')
from campaign import panel
from runner import pair
from pathlib import Path
import time
if __name__=='__main__':
    lane=int(sys.argv[1])
    count=int(sys.argv[2])
    group=sys.argv[3]
    cases=panel+(['stack','extreme','xfer_p2','xfer_loss'] if group=='compressed' else [])
    for i in range(lane,len(cases),count):
        k=cases[i]
        for r in range(3):
            pair(group,k,0,(r+i)%2,rep=r,policy=group,gb=2)
