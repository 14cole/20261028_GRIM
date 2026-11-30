"""Run a fresh, native fixed-mesh job, both polarizations, strict numerical gates."""
import argparse, json, os, resource, time
wall=time.perf_counter();cpu=time.process_time()
import numpy as np
from compare import ROOT, install, far
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
from ghost_backend.runs.quality import accuracy_target_policy
p=argparse.ArgumentParser();p.add_argument('case');p.add_argument('variant');p.add_argument('repeat',type=int);p.add_argument('--frequency',type=float,default=8);p.add_argument('--degree',type=int,default=3);p.add_argument('--standard',action='store_true');a=p.parse_args()
prefix=ROOT/'results'/f'{a.case}-{a.variant}-{a.repeat}'
if a.standard:prefix=prefix.with_name('standard-'+prefix.name)
install(a.variant)
before=far.far_block
times={}
def instrument(table,k,obs,src,w,phi,on,sn,mask,obs_d,s,dk,mirror):
    t=time.process_time()
    result=before(table,k,obs,src,w,phi,on,sn,mask,obs_d,s,dk,mirror)
    if result is not None:
        key=str((len(w),phi.shape[1],bool(s),bool(dk),bool(mirror)))
        row=times.setdefault(key,{'calls':0,'cpu':0.})
        row['calls']+=1;row['cpu']+=time.process_time()-t
    return result
far.far_block=instrument
snap=build_geometry_snapshot(*parse_geometry((ROOT/'inputs'/(a.case+'.geo')).read_text()))
angles=np.arange(0,360,2)
with cpu_allocation_scope(1):
    if a.standard:
        result=solve_monostatic_rcs_2d_certified(snap,[a.frequency],angles.tolist(),geometry_units='meters',mesh_convergence_policy=accuracy_target_policy('standard'),
                 execution_options={**efficient_defaults(),'factorization':'dense','assembly_threads':1,'blas_threads':1})
    else:
        result=solve_monostatic_rcs_2d(snap,[a.frequency],angles.tolist(),geometry_units='meters',compute_condition_number=True,strict_quality_gate=True,
                execution_options=dict(mesh_strategy='global',basis_order=a.degree,mesh_grading=False,factorization='dense',assembly_threads=1,blas_threads=1,rhs_compression='auto'))
fields={}
for pol,out in [('TE','VV'),('TM','HH')]:
    series=result['co_solved_samples'][out]
    fields[pol]=np.array([complex(k['rcs_amp_real'],k['rcs_amp_imag']) for k in series])
    assert fields[pol].shape==(180,) and np.isfinite(fields[pol]).all()
np.savez_compressed(str(prefix)+'.npz',angles=angles,**fields)
meta=result['metadata']
out={k:meta.get(k) for k in ['runtime_profile','condition_est_max','panel_count','dense_largest_system','quality_gate','residual_norm_max','mesh_convergence_certified','polynomial_degree','mesh_search']}
out.update(wall=time.perf_counter()-wall,cpu=time.process_time()-cpu,rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,far=times)
prefix.with_suffix('.json').write_text(json.dumps(out,indent=2))
print(a.case,a.variant,out['cpu'],out['panel_count'],out['dense_largest_system'],times,flush=True)
