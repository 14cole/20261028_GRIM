"""One independent fresh process for one sheet and policy, with 180-angle fields."""
import json, resource, sys, time
from pathlib import Path
import numpy as np

checkout, count, target, directory=sys.argv[1:]; count=int(count); t=float(target)
sys.path.insert(0,str(Path(checkout).resolve()/'tools/GHOST'))
from ghost_backend.execution.options import efficient_defaults,cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified

out=Path(directory); out.mkdir(exist_ok=True,parents=True); stem=f'n{count}_{target}';root=Path(__file__).resolve().parent
text=(root/'references/n1024_p3.geo').read_text().replace('properties: 1 1024 40 0 0',f'properties: 1 {count} 40 0 0'); (out/(stem+'.geo')).write_text(text)
angles=np.arange(0.,360.,2.); opts=dict(efficient_defaults(),blas_threads=1,assembly_threads=1)
policy=dict(fine_factor=1.5,complex_max_limit=t,complex_rms_limit=t/2,rms_limit_db=20*t,max_abs_limit_db=100*t,phase_rms_limit_deg=200*t,phase_max_limit_deg=1000*t)
d=dict(n=count,target=t,policy=policy); start=time.monotonic()
try:
    snap=build_geometry_snapshot(*parse_geometry(text))
    with cpu_allocation_scope(1):
        result=solve_monostatic_rcs_2d_certified(geometry_snapshot=snap,frequencies_ghz=[3.],elevations_deg=angles.tolist(),geometry_units='meters',mesh_convergence_policy=policy,execution_options=opts)
    md=result['metadata']; raw={'angles':angles}
    for ch,pol in [('VV','TE'),('HH','TM')]:
        raw[pol]=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in result['co_solved_samples'][ch]])
    np.savez_compressed(out/(stem+'.npz'),**raw)
    d.update(status='returned',metadata={k:md.get(k) for k in ['mesh_convergence_certified','mesh_convergence','adaptive_mesh','panel_count','polynomial_degree','quality_gate']})
except Exception as e:
    d.update(status='refused',error=f'{type(e).__name__}: {e}')
d.update(solve_wall=time.monotonic()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(out/(stem+'.json')).write_text(json.dumps(d,indent=1,default=str)+'\n'); print(stem,d['status'],d.get('error',''),flush=True)
