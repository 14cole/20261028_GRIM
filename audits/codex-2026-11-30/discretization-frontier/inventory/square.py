"""Can an exact circle fit to every supplied vertex identify the intended shape?"""
import argparse
import json
from pathlib import Path
import sys
import time
import numpy as np
from scipy import special

p=argparse.ArgumentParser()
p.add_argument('checkout',type=Path);p.add_argument('frequency',type=float);p.add_argument('out',type=Path)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
root=a.checkout.resolve()/'tools/GHOST'
sys.path.insert(0,str(root))
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.runs.setup import DEFAULT_QUALITY,two_d_request
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
from ghost_backend.io.solver_export import export_solver_result

f=a.frequency
path=root/'ghost_backend/geometry/geometries/material_examples/type2_pec.geo'
snap,mat=load_geometry_snapshot(str(path),{})
pts=np.array([[e['x1'],e['y1']] for e in snap['segments'][0]['point_pairs']])
center=pts.mean(axis=0)
radius=np.mean(np.linalg.norm(pts-center,axis=1))
assert np.ptp(np.linalg.norm(pts-center,axis=1))<1e-14
angles=np.arange(0,360,2)
with cpu_allocation_scope(1):
    req=two_d_request([f],angles,'meters',True,'standard','monostatic',None)
    r=solve_monostatic_rcs_2d_certified(snap,[f],angles,geometry_units='meters',material_base_dir=mat,
        mesh_convergence_policy=accuracy_target_policy('standard'),quality_thresholds=DEFAULT_QUALITY,
        solver_method=req['solver_method'],execution_options=req['execution_options'])
export_solver_result(r,str(a.out/'square.grim'),source_path=path.name)
with np.load(a.out/'square.grim',allow_pickle=False) as z:
    assert np.array_equal(z['azimuths'],angles) and z['polarizations'].tolist()==['VV','HH']
    square=z['rcs_complex'][:,0,0,:]
k=2*np.pi*f*1e9/299792458
n=np.arange(-70,71)
directions=np.column_stack([np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))])
models={}
raw={'square':square,'angles':angles}
for name,rad in [('vertex_fit',radius),('same_area',0.1/np.sqrt(np.pi))]:
    coefs=[-special.jvp(n,k*rad)/special.h2vp(n,k*rad),-special.jv(n,k*rad)/special.hankel2(n,k*rad)]
    circle=-4j*np.exp(2j*k*(directions@center))[:,None]*np.array([np.sum((-1.)**n*coeff) for coeff in coefs])
    raw[name]=circle
    err=np.max(abs(circle-square),axis=0)/np.max(abs(square),axis=0)
    models[name]=dict(radius_m=rad,complex_discrepancy_from_shipping_square=dict(TE=err[0],TM=err[1]))
np.savez_compressed(a.out/'comparisons.npz',**raw)
m=r['metadata']
res=dict(frequency_ghz=f,standards_gate=m['mesh_convergence_certified'],quality=m['quality_gate']['passed'],
    square_panels=m['panel_count_max'],vertex_fit_max_radial_residual_m=np.max(abs(np.linalg.norm(pts-center,axis=1)-radius)),
    models=models)
assert res['standards_gate'] and res['quality']
(a.out/'score.json').write_text(json.dumps(res,indent=2)+'\n')
print(f,res['models'])
