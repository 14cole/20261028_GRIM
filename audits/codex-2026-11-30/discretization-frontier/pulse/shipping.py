import argparse
import json
import os
from pathlib import Path
import resource
import sys
import time
import numpy as np

pr=argparse.ArgumentParser()
pr.add_argument('repo',type=Path)
pr.add_argument('case',choices=('square','L'))
pr.add_argument('tone')
pr.add_argument('sub',type=int)
pr.add_argument('--suffix',default='')
a=pr.parse_args()
root=Path(__file__).resolve().parent
scales={'mode':1., 'mode-up1pc':1.01, 'mode-up01pc':1.001, 'mode-down01pc':.999}
freq = 299792458/2/.1*np.sqrt(2)*1e-9*scales[a.tone] if a.tone in scales else float(a.tone)
angle=np.arange(0.,360.,2.)
sys.path.insert(0,str(a.repo.resolve()/'tools/GHOST'))
from ghost_backend.runs.setup import DEFAULT_QUALITY
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.execution.options import efficient_defaults, cpu_allocation_scope
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.runs.setup import two_d_request
from ghost_backend.io.solver_export import export_solver_result

name=f'{a.case}-{a.tone}-galerkin{a.sub}'+a.suffix
src=root/'refs'/(name+'.geo')
src.write_text((root/'fixtures'/(a.case+'.geo')).read_text().replace('properties: 2 0 0 0 0',f'properties: 2 {a.sub} 0 0 0'))
start=time.perf_counter()
snap,mat=load_geometry_snapshot(str(src),{})
opts=dict(efficient_defaults(),mesh_strategy='global',basis_order=3,mesh_grading=True,factorization='dense',assembly_threads=1,blas_threads=1)
with cpu_allocation_scope(1):
    kw=dict(geometry_units='meters',material_base_dir=mat,quality_thresholds=DEFAULT_QUALITY)
    if a.sub == 0:
        request=two_d_request([freq],angle.tolist(),'meters',True,'standard','monostatic',None)
        opts=dict(request['execution_options'],assembly_threads=1,blas_threads=1)
        r=solve_monostatic_rcs_2d_certified(snap,[freq],angle.tolist(),execution_options=opts,solver_method=request['solver_method'],
             mesh_convergence_policy=accuracy_target_policy('standard'),**kw)
    else:
        r=solve_monostatic_rcs_2d(snap,[freq],angle.tolist(),execution_options=opts,
             strict_quality_gate=True,compute_condition_number=True,**kw)
meta=r['metadata']
out=root/'refs'/(name+'.grim')
export_solver_result(r,str(out),source_path=src.name)
with np.load(out,allow_pickle=False) as z:
    assert np.array_equal(angle,z['azimuths']) and np.array_equal(z['polarizations'],['VV','HH'])
    np.savez_compressed(out.with_suffix('.npz'),angles=angle,TE=z['rcs_complex'][:,0,0,0],TM=z['rcs_complex'][:,0,0,1])
record=dict(label=name,ghz=freq,requested_sub_per_edge=a.sub,panels=meta['panel_count'],degree=meta['polynomial_degree'],dofs=meta['dense_largest_system'],
            passed=meta['quality_gate']['passed'],wall_s=time.perf_counter()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
out.with_suffix('.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record),flush=True)
