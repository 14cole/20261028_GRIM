"""Run the uninstrumented public solver; only the reference case uses a fixed P3 mesh."""
import argparse,json,resource,sys,time
from common import *
pp=argparse.ArgumentParser(description=__doc__);pp.add_argument('checkout',type=Path);pp.add_argument('shape',choices=list(N));pp.add_argument('route',choices=['reference','stock','research']);pp.add_argument('count',type=int,help='Negative PPW or positive fixed count');pp.add_argument('target',type=float);pp.add_argument('--margin',type=float,default=1.);pp.add_argument('--mult',type=int,default=1);a=pp.parse_args()
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d,solve_monostatic_rcs_2d_certified
out=ROOT/('references' if a.route=='reference' else 'results');out.mkdir(exist_ok=True);key=f'{a.route}-{a.shape}-n{a.count}-t{a.target:g}-g{a.margin:g}-m{a.mult}'; source=out/(key+'.geo');source.write_text(geometry(a.shape,a.count,a.mult)); start=time.perf_counter();snap=build_geometry_snapshot(*parse_geometry(source.read_text()))
t=a.target;opts=dict(efficient_defaults(),assembly_threads=1,blas_threads=1);policy=dict(fine_factor=1.5,complex_max_limit=t*a.margin,complex_rms_limit=t/2,max_abs_limit_db=100*t,rms_limit_db=20*t,phase_max_limit_deg=1000*t,phase_rms_limit_deg=200*t)
rec=dict(shape=a.shape,route=a.route,count=a.count,target=a.target,margin_on_complex_max=a.margin,policy=policy,geometry=source.name,frequency=FREQ[a.shape]);args=dict(geometry_snapshot=snap,frequencies_ghz=[FREQ[a.shape]],elevations_deg=ANG.tolist(),geometry_units='meters')
try:
    with cpu_allocation_scope(1):
        if a.route=='reference':
            opts.update(basis_order=3,mesh_strategy='global',factorization='dense',mesh_grading=False);r=solve_monostatic_rcs_2d(**args,execution_options=opts,strict_quality_gate=True,compute_condition_number=True)
        else:
            if a.route=='research':opts.update(research_small_job_p3=True)
            r=solve_monostatic_rcs_2d_certified(**args,execution_options=opts,mesh_convergence_policy=policy)
    m=r['metadata']; raw=fields(r); assert all(z.shape==(180,) and np.isfinite(z).all() for z in raw.values());np.savez_compressed(out/(key+'.npz'),angles=ANG,**raw)
    rec.update(returned=True,metadata={k:v for k,v in m.items() if k in ('polynomial_degree','panel_count','quality_gate','adaptive_mesh','mesh_convergence','mesh_convergence_certified','linear_backend','dense_largest_system','condition_est_max','research_small_job_p3') or 'research' in k})
except Exception as exc:rec.update(returned=False,exception=f'{type(exc).__name__}: {exc}',evidence=getattr(exc,'evidence',{}))
rec.update(solve_wall=time.perf_counter()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(out/(key+'.json')).write_text(json.dumps(rec,indent=1,default=str)+'\n');print(key,rec['returned'],rec.get('metadata',{}).get('polynomial_degree'),round(rec['solve_wall'],2),rec.get('exception','')[:110],flush=True)
