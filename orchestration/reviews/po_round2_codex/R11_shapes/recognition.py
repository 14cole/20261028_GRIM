"""Known shape classifications, without any field calculation."""
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path
import sys
import os
for name in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:
    os.environ[name]='1'
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]))
import numpy as np
from scipy.spatial.transform import Rotation
from GRIM_Backend.tests.test_assembly_features import box
from GRIM_Backend.tests.test_assembly_mesh import round_mesh
from GRIM_Backend.po.calculation.round_body import find_round_body
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape

KINDS = ('sphere','cylinder','paired_cylinders','ellipsoid','box')


def trial(i, rotate=True, translate=True, binary=True):
    rng=np.random.default_rng(8111200+i)
    kind=KINDS[i%5]
    n=int(rng.choice([16,24,32,40]))
    r=float(10**rng.uniform(-2,1))
    height=r*float(rng.uniform(1,3))
    if kind in ('sphere','ellipsoid'):
        t=np.linspace(0,np.pi,n//2+1)
        rad=r*np.sin(t)
        rad[[0,-1]]=0.
        tri=round_mesh(np.column_stack((rad,r*np.cos(t))),n)
        if kind=='ellipsoid':
            tri*=np.array([1.45, .62, 1.])
    elif kind=='box':
        tri=box((2*r, 1.6*r, height))
    else:
        def cylinder(top,bottom):
            return round_mesh([(0,top),(r,top),(r,bottom),(0,bottom)],n)
        tri=(cylinder(height/2,-height/2) if kind=='cylinder' else
             np.concatenate([cylinder(height/2,0),cylinder(0,-height/2)]))
    rot=Rotation.random(random_state=rng).as_matrix()
    center=rng.uniform(-4,4,size=3)*r
    if not rotate:
        rot=np.eye(3)
    if not translate:
        center=np.zeros(3)
    transformed=tri@rot.T+center
    if binary:
        transformed=transformed.astype(np.float32).astype(float)
    row=dict(case=i,kind=kind,sides=n if kind!='box' else '',radius_or_halfwidth=r,
             faces_in=len(tri),faces_after='',expected=kind in KINDS[:3],found='',correct=False,
             axis_error_deg='',center_offset_over_radius='',radius_error_fraction='',exception='')
    try:
        faces=MeshShape(transformed).triangles
        row['faces_after']=len(faces)
        result=find_round_body(faces)
        row['found']=result is not None
        row['correct']=row['expected']==row['found']
        if result is not None and row['expected']:
            axis=result.axis
            row['center_offset_over_radius']=np.linalg.norm(np.cross(center-result.foot,axis))/r
            if kind!='sphere':
                row['axis_error_deg']=np.rad2deg(np.arccos(np.clip(abs(axis@rot[:,2]),0,1)))
            row['radius_error_fraction']=abs(result.outline[:,0].max()/r-1)
    except Exception as exc:
        row['exception']=f'{type(exc).__name__} {exc}'
    return row


if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        records=list(pool.map(trial,range(1000),chunksize=5))
    with (HERE/'cases.csv').open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(records[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(records)
    for k in KINDS:
        subset=[row for row in records if row['kind']==k]
        print(k,len(subset),sum(r['correct'] for r in subset),sum(bool(r['exception']) for r in subset))
        for col in ['center_offset_over_radius','radius_error_fraction','axis_error_deg']:
            nums=[r[col] for r in subset if r[col]!='']
            if nums:
                print(col,np.median(nums),max(nums))
