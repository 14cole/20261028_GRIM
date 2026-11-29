"""One fresh fixed-mesh 4 GHz, 360-angle scalar TM PEC benchmark."""
import argparse
import json
from pathlib import Path
import re
import resource
import sys
from time import perf_counter
from unittest.mock import patch
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon

p=argparse.ArgumentParser()
p.add_argument('checkout',type=Path)
p.add_argument('case',choices=['polygon','slot'])
p.add_argument('method',choices=['ghost','ny'])
p.add_argument('n',type=int,help='specified segments per input edge or Nyström polynomial order')
p.add_argument('depth',type=int)
p.add_argument('output',type=Path)
a=p.parse_args()
here=Path(__file__).resolve().parent
src=here.parent/'alternative'
sys.path.insert(0,str(src));sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from panelized import panel_operators
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope,execution_scope
from ghost_backend.twod import solver
angle=np.arange(360)
kdir=2*np.pi*4e9/299792458.
case='slot_p8.geo' if a.case=='slot' else 'polygon_p2.geo'
rec=dict(case=a.case,method=a.method,n=a.n,depth=a.depth)
t0=perf_counter()
geo=(src/case).read_text()
if a.method=='ghost':
    geo,num=re.subn(r'properties: 2 \d+ 0 0 0',f'properties: 2 {a.n} 0 0 0',geo)
    assert num==1
snap=build_geometry_snapshot(*parse_geometry(geo))
seg=snap['segments'][0]
assert len(snap['segments'])==1 and int(seg['seg_type'])==2
pairs=seg['point_pairs']
start=np.array([[s['x1'],s['y1']] for s in pairs])
stop=np.array([[s['x2'],s['y2']] for s in pairs])
assert np.array_equal(np.roll(start,-1,axis=0),stop)
vertices=start[::-1]
area2=np.sum(vertices[:,0]*np.roll(vertices[:,1],-1)-vertices[:,1]*np.roll(vertices[:,0],-1))
assert area2>0
if a.method=='ghost':
    original=solver._solve_multi_region_indirect
    def clocked(*args,**kw):
        t=perf_counter()
        r=original(*args,**kw)
        rec['numeric_s']=perf_counter()-t
        return r
    opts=dict(mesh_strategy='global',basis_order=1,assembly_threads=1,blas_threads=1,
              factorization='dense',rhs_compression='off',angle_batch_size=128)
    with cpu_allocation_scope(1),execution_scope(opts),patch.object(solver,'_solve_multi_region_indirect',clocked):
        r=solver.solve_monostatic_rcs_2d_single_polarization(snap,[4.],angle.tolist(),'TM',
                   geometry_units='meters',compute_condition_number=True,strict_quality_gate=True)
    assert r['metadata']['quality_gate']['passed'] and 'numeric_s' in rec
    arr=np.array([complex(s['rcs_amp_real'],s['rcs_amp_imag']) for s in r['samples']])
    rec['dim']=r['metadata']['panel_count']
    rec['residual']=max(float(s['linear_residual']) for s in r['samples'])
else:
    t=perf_counter()
    A,z,w,no=panel_operators(vertices,kdir,a.n,a.depth)
    rec['build_s']=perf_counter()-t
    fac=lu_factor(A)
    rcond,info=zgecon(fac[0],np.linalg.norm(A,1))
    assert info==0 and rcond>0
    rec['condition']=1/rcond
    arr=np.empty(len(angle),complex)
    residual=0.
    for j in range(0,len(angle),128):
        sl=slice(j,j+128);ang=np.deg2rad(angle[sl])
        d=np.array([np.cos(ang),np.sin(ang)])
        inc=np.exp(1j*kdir*z@d)
        sol=lu_solve(fac,-inc)
        arr[sl]=np.sum(-w[:,None]*inc*1j*kdir*(no@d+1)*sol,axis=0)
        residual=max(residual,float(np.max(np.linalg.norm(A@sol+inc,axis=0)/np.linalg.norm(inc,axis=0))))
    rec.update(numeric_s=perf_counter()-t,dim=len(z),residual=residual)
rec['file_to_field_s']=perf_counter()-t0
rec['peak_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
assert arr.shape==(360,) and np.isfinite(arr).all()
a.output.parent.mkdir(parents=True,exist_ok=True)
np.save(a.output.with_suffix('.npy'),arr)
a.output.with_suffix('.json').write_text(json.dumps(rec,indent=2)+'\n')
print(rec['case'],rec['method'],a.n,a.depth,round(rec['numeric_s'],3),round(rec['peak_mib']),flush=True)
