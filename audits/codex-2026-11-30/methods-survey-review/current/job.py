"""Check real published Standard automatic path and a targeted one-shot, on baseline and current main."""
import os,sys,time,json,resource
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
tag=sys.argv[2];freq=float(sys.argv[3]);which=sys.argv[4]
dest=here/'results';dest.mkdir(exist_ok=True)
sys.path.insert(0,str(root/'tools/GHOST'))
os.environ['GRIM_ROOT']=str(root)
sys.path.insert(0,str(here.parent/'claude/audits/claude-2026-11-30/precision-review'))
import fx
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
from ghost_backend.twod import solver
from ghost_backend.runs.quality import accuracy_target_policy
angles=np.arange(0.,360.,2.)
ppw=40 if which in ('specified','standard40') else 20
fx.FIXTURES['twin']=(freq,)+fx.FIXTURES['twin'][1:]
lit=fx.text('twin',density=ppw)
key=f'{tag}-twin{freq}-{which}'
(dest/(key+'.geo')).write_text(lit)
start=time.perf_counter()
snap=build_geometry_snapshot(*parse_geometry(lit))
args=dict(geometry_snapshot=snap,frequencies_ghz=[freq],elevations_deg=angles.tolist(),geometry_units='meters')
rec={'source':tag,'fixture':'twin','GHz':freq,'route':which,'input_ppw':ppw}
try:
    with cpu_allocation_scope(1):
        opts=dict(efficient_defaults(),assembly_threads=1,blas_threads=1)
        if which=='specified':
            opts.update(mesh_strategy='global',basis_order=1,factorization='dense',mesh_grading=False,rhs_compression='off')
            r=solver.solve_monostatic_rcs_2d(**args,execution_options=opts,strict_quality_gate=True,compute_condition_number=True)
        else:
            if which.startswith('standard'):
                args['mesh_convergence_policy']=accuracy_target_policy('standard')
            r=solver.solve_monostatic_rcs_2d_certified(**args,execution_options=opts)
    res={p:np.array([complex(s['rcs_amp_real'],s['rcs_amp_imag']) for s in r['co_solved_samples'][lab]]) for p,lab in [('TE','VV'),('TM','HH')]}
    np.savez_compressed(dest/(key+'.npz'),angles=angles,**res)
    rec.update(returned=True,meta={k:r['metadata'].get(k) for k in ['quality_gate','mesh_convergence','panel_count','polynomial_degree','condition_est_max']})
except (ValueError,RuntimeError) as ex:
    rec.update(returned=False,message=str(ex))
rec.update(wall_from_parsing_s=time.perf_counter()-start,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(dest/(key+'.json')).write_text(json.dumps(rec,indent=2,default=str)+'\n')
print(key,rec['returned'],rec.get('message','')[:120],flush=True)
