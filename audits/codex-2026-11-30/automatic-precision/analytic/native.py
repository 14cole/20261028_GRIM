"""Observe all real mesh tries in the public Automatic path, without altering their values."""
import argparse,json,resource,sys,time
from pathlib import Path
from unittest.mock import patch
import numpy as np
from common import *
ap=argparse.ArgumentParser();ap.add_argument('checkout',type=Path);ap.add_argument('shape');ap.add_argument('facets',type=int);ap.add_argument('limit');ap.add_argument('--fixed',type=int,default=0);ap.add_argument('--degree',type=int,default=3);ap.add_argument('--out',type=Path,default=HERE/'results');ap.add_argument('--ppw',type=int);ap.add_argument('--coupled',action='store_true');ap.add_argument('--factor',type=float,default=1.5);a=ap.parse_args()
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import automatic_run,cpu_allocation_scope,execution_scope
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.twod import solver

geo=geometry(a.shape,a.facets,-a.ppw if a.ppw else a.fixed)
a.out.mkdir(parents=True,exist_ok=True)
name=f'{a.shape}{a.facets}_{a.limit}'+(f'_s{a.fixed}p{a.degree}' if a.fixed else '')
if a.ppw: name+=f'_w{a.ppw}'
if a.coupled: name+='_coupled'
if a.factor!=1.5: name+=f'_f{a.factor:g}'
source=a.out/(name+'.geo');source.write_text(geo)
start=time.perf_counter()
snap=build_geometry_snapshot(*parse_geometry(source.read_text()))
route=automatic_run('monostatic')
opts=dict(route['execution_options'],assembly_threads=1,blas_threads=1)
policy=accuracy_target_policy('standard');policy['fine_factor']=a.factor
if a.limit!='standard':policy['complex_max_limit']=float(a.limit)
if a.coupled:
    t=float(a.limit); policy.update(complex_max_limit=t,complex_rms_limit=t/2,max_abs_limit_db=100*t,rms_limit_db=20*t,phase_max_limit_deg=1000*t,phase_rms_limit_deg=200*t)
history=[]; arrays={'angles':ANG}
record=dict(facets=a.facets,shape=a.shape,set_limit=a.limit,policy=policy,history=history)
orig=solver.solve_monostatic_rcs_2d
def traced(*args,**kw):
    t=time.perf_counter()
    r=orig(*args,**kw)
    m=r['metadata']
    ch=fields(r)
    h=dict(panels=int(m['panel_count']),unknowns=int(m['dense_largest_system']),order=m.get('polynomial_degree',m.get('basis_order')),s=time.perf_counter()-t,quality=m.get('quality_gate',{}).get('passed'))
    for k,v in m.items():
        if 'basis_order' in k or k in ('mesh_strategy_used','polarization_internal'): h[k]=v
    for pol,vec in ch.items():arrays[f'level{len(history)}_{pol}']=vec
    history.append(h)
    return r
try:
    if a.fixed:
        opts.update(factorization='dense',basis_order=a.degree,mesh_strategy='global',mesh_grading=False,angle_batch_size=128)
    with cpu_allocation_scope(1),execution_scope(opts,limit_blas=True),patch.object(solver,'solve_monostatic_rcs_2d',traced):
        if a.fixed:
            res=traced(snap,[GHz],ANG.tolist(),geometry_units='meters',strict_quality_gate=True,compute_condition_number=True)
        else:
            res=solver.solve_monostatic_rcs_2d_certified(snap,[GHz],ANG.tolist(),geometry_units='meters',mesh_convergence_policy=policy,solver_method=route['solver_method'])
    record.update(success=True)
    arrays.update(fields(res))
    md=res['metadata']
    record.update(certified=md.get('mesh_convergence_certified',False),gate=md.get('mesh_convergence'),metadata={k:v for k,v in md.items() if any(q in k for q in ['adaptive','grading','basis_order','attempt','panel_count'])})
except Exception as exc:
    record.update(success=False,exception=repr(exc),failure_evidence=getattr(exc,'evidence',{}))
record.update(wall=time.perf_counter()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(a.out/(name+'.json')).write_text(json.dumps(record,default=str,indent=2)+'\n')
np.savez_compressed(a.out/(name+'.npz'),**arrays)
print(name,record['success'], [(r['panels'],r['unknowns']) for r in history],round(record['wall'],3),record.get('exception','')[:200],flush=True)
