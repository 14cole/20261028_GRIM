"""Additional MFS densities for two cases that initially missed reference
acceptance. The measurement threshold is unchanged."""
import json
from cases import EDGES,mfs,MAX_REF_RESIDUAL,MAX_REF_CHANGE_DB
from check import db,packet

for name,grid in [('disk',[(32,68,1.7),(56,80,2.0),(80,96,2.4)]),
                  ('cone-hi',[(56,80,2.6),(72,96,3.0),(88,104,3.3)])]:
    prev=None
    for n,q,d in grid:
        v,r=mfs(name.split('-')[0],*EDGES[name],n=n,quad=q,offset=d,disk_shift=name=='disk')
        change=None if prev is None else db(v/prev)
        accepted=bool(n==grid[-1][0] and abs(change)<=MAX_REF_CHANGE_DB and r<MAX_REF_RESIDUAL)
        print(json.dumps(packet(name,v,n=n,quad=q,offset=d,resid=r,step_dB=change,accepted=accepted)),flush=True)
        prev=v
