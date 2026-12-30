"""Necessary storage for the in-memory fourfold implementation. No timing projection."""
import csv,math,sys
from pathlib import Path
import numpy as np
from vehicle import area
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tools/GHOST')]
from GRIM_Backend.geometry.surface import read_surface_blocks
t=read_surface_blocks(str(ROOT/'GRIM_Backend/po/example/rocket.exo'))[0]*np.array([8/6,96/60,8/6])*.0254
s=area(t)
def bytes_live(n,eq):
    sectors=4*8*(n*(n+1)//2 if eq=='EFIE' else n*n)
    lu=16*n*n
    loads=3*16*4*n*288
    return sectors+lu+loads
def block_size(triangles):
    # Three times the triangle count is twice the number of edges.
    return 3*math.ceil(triangles/8)
with (HERE/'storage.csv').open('w') as fp:
    w=csv.writer(fp,lineterminator='\n')
    w.writerow(['GHz','area_m2','edge_cap_mm','min_faces','min_n','min_EFIE_GiB','min_CFIE_GiB'])
    for f in [3,5,10]:
        cap=.299792458/(10*f)
        n=block_size(4*s/(math.sqrt(3)*cap*cap))
        w.writerow([f,s,cap*1000,n*8//3,n,*[bytes_live(n,eq)/2**30 for eq in ('EFIE','CFIE')]])
with (HERE/'ceiling.csv').open('w') as fp:
    w=csv.writer(fp,lineterminator='\n')
    w.writerow(['GiB','equation','max_possible_n','max_possible_RWG','max_possible_faces'])
    for gib in [16,32,64]:
        for eq in ['EFIE','CFIE']:
            n=0
            while bytes_live(n+3,eq)<=gib*2**30:n+=3
            w.writerow([gib,eq,n,4*n,8*n//3])
