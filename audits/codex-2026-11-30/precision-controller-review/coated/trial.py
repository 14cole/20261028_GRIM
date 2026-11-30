"""Actual certified controller, 180 monostatic directions, per-process cost."""
import time
start=time.monotonic()
import argparse,json,resource,sys
from common import *
p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('case',choices=FREQ);p.add_argument('count',type=int);p.add_argument('target',type=float);p.add_argument('--baseline',action='store_true');p.add_argument('--margin',type=float,default=1.)
p.add_argument('--graded',type=int,default=0,help='regular intervals before three dyadic end layers');a=p.parse_args();sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
out=HERE/'runs';out.mkdir(exist_ok=True);tag=f'{a.case}-n{a.count}-t{a.target:g}-'+('stock' if a.baseline else f'p3-{a.margin:g}'); tag += (f'-g{a.graded}' if a.graded else ''); st=out/tag
geo=geometry(subdiv(OUTER,a.graded,3),subdiv(CORE,a.graded,3),a.count) if a.graded else geometry(OUTER,CORE,a.count);(out/(tag+'.geo')).write_text(geo);pol=policy(a.target*a.margin); opt=dict(efficient_defaults(),assembly_threads=1,blas_threads=1)
if not a.baseline: opt['research_small_job_p3']=True
r=dict(case=a.case,frequency_ghz=FREQ[a.case],target=a.target,margin=a.margin,n=a.count,baseline=a.baseline,graded=a.graded,policy=pol,public_mesh='automatic',solver_checkout=str(a.checkout))
try:
    snap=build_geometry_snapshot(*parse_geometry(geo)); t=time.monotonic()
    with cpu_allocation_scope(1): res=solve_monostatic_rcs_2d_certified(geometry_snapshot=snap,frequencies_ghz=[FREQ[a.case]],elevations_deg=ANGLES.tolist(),geometry_units='meters',mesh_convergence_policy=pol,execution_options=opt)
    fields,md=samples(res);r.update(status='published',solve_wall_s=time.monotonic()-t,metadata=md);np.savez_compressed(out/(tag+'.npz'),**fields)
except Exception as exc:
    import traceback
    r.update(status='refused',exception=type(exc).__name__,reason=str(exc),trace=traceback.format_exc())
r.update(process_wall_s=time.monotonic()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024);(out/(tag+'.json')).write_text(json.dumps(r,indent=1,default=str)+'\n');print(tag,r['status'],round(r['process_wall_s'],3),r.get('reason','')[:150],flush=True)
