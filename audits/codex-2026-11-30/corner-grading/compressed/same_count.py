"""Generate uniform panels matching the actual shipping panel count of the strong graded case.

The calibration observes only pre-factorization mesh size. It never reads output fields.
"""
from pathlib import Path
from unittest.mock import patch
import argparse,sys,tempfile,json
import numpy as np
from fixtures import xy,media

root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('--target',type=int,default=543);a=p.parse_args()
sys.path.insert(0,str(a.repo.resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.twod import solver

class HaveMesh(BaseException):
    pass
def mesh_only(mesh,*args,**kwargs):
    raise HaveMesh(len(mesh.elements))
def src(total):
    each,extra=divmod(total,len(xy)); pts=[]
    for i,(u,v) in enumerate(zip(xy,np.roll(xy,-1,axis=0))):
        count=each+(i<extra)
        pts.extend(u+(v-u)*(np.arange(count)/count)[:,None])
    pts=np.array(pts)[::-1]
    rows=['Title: Asymmetric recessed dielectric prism, exact DOF uniform control','Segment: dielectric outline','properties: 3 1 0 1 0']
    rows+=[' '.join(format(float(z),'.17g') for z in (*u,*v)) for u,v in zip(pts,np.roll(pts,-1,axis=0))]
    return '\n'.join([*rows,'IBCS_Resistances:','','Dielectrics:','1 '+' '.join(str(x) for x in media),''])
history=[]
with patch.object(solver,'_solve_dielectric_indirect',mesh_only),cpu_allocation_scope(1):
    for total in [a.target-12,*range(a.target-20,a.target-3)]:
        geom=src(total);s=build_geometry_snapshot(*parse_geometry(geom))
        try:
            solver.solve_monostatic_rcs_2d(s,[4.],[0.],geometry_units='meters',execution_options={'basis_order':2,'factorization':'dense','mesh_strategy':'global','assembly_threads':1,'blas_threads':1})
        except HaveMesh as e:
            size=int(e.args[0]);history.append((total,size))
            if size==a.target:
                (root/'fixtures'/'uniform_match.geo').write_text(geom)
                (root/'fixtures'/'match.json').write_text(json.dumps(dict(target=a.target,attempts=history,input_edges=total),indent=2)+'\n')
                break
    else:raise RuntimeError(history)
print(history)
