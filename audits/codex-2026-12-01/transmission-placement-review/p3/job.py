from pathlib import Path
import json,time,resource,sys,os
start=time.perf_counter()
import numpy as np
from fixtures import geometry,canonical,uniform,ROOT,SURVEY,multi
sys.path.insert(0,str(SURVEY.parents[1]/'claude-2026-11-29/discretization-study'))
import methods
case,split,variant,ppw,depth,prefix=sys.argv[1:]
split=int(split);ppw=float(ppw);depth=int(depth);out=Path(prefix)
ch,media,ghz=geometry(case,split)
angles=np.arange(0.,360.,2.)
if variant=='canonical':
    ch=canonical(ch)
    orig=geometry(case,1)[0]
    assert all(np.array_equal(x[0],y[0]) for x,y in zip(ch,orig))
if variant in ('project','bisect'):
    from functools import partial
    from place_modes import place
    multi.place=partial(place,project=(variant=='project'),bisect=(variant=='bisect'))
if variant in ('auto','strict'): text=multi.geo(ch,media)
elif variant=='uniform': text=uniform(ch,media,ghz,ppw)
else: text=multi.geo(ch,media,fixed=(1/ppw,depth),ghz=ghz,rule=variant!='corners')
out.with_suffix('.geo').write_text(text)
rec=dict(ghz=ghz,case=case,split=split,variant=variant,ppw=ppw,depth=depth,placement_from_start=time.perf_counter()-start)
try:
    if variant=='strict':
        from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
        from ghost_backend.runs.quality import accuracy_target_policy
        from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
        from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
        target=.001;policy=dict(accuracy_target_policy('standard'),complex_max_limit=target,complex_rms_limit=target/2,
              rms_limit_db=20*target,max_abs_limit_db=100*target,phase_rms_limit_deg=200*target,phase_max_limit_deg=1000*target)
        with cpu_allocation_scope(1):
            val=solve_monostatic_rcs_2d_certified(geometry_snapshot=build_geometry_snapshot(*parse_geometry(text)),geometry_units='meters',
                 frequencies_ghz=[ghz],elevations_deg=angles.tolist(),mesh_convergence_policy=policy,
                 execution_options=dict(efficient_defaults(),assembly_threads=1,blas_threads=1))
        m=val['metadata']
        ret={p:np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in val['co_solved_samples'][s]]) for p,s in [('TE','VV'),('TM','HH')]}
        ret['info']=dict(panels=m.get('panel_count'),unknowns=m.get('dense_largest_system'),degree=m.get('polynomial_degree'),certified=m.get('mesh_convergence_certified'))
    elif variant=='auto':ret=methods.ghost(text,ghz,angles,threads=1,certified=True)
    else:ret=methods.ghost(text,ghz,angles,threads=1,factorization='dense',basis_order=3)
    np.savez_compressed(out.with_suffix('.npz'),angles=angles,TE=ret['TE'],TM=ret['TM'])
    rec.update(ret['info'],computed=True)
except Exception as e:
    rec.update(computed=False,reason=str(e))
rec.update(wall_inside=time.perf_counter()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
out.with_suffix('.json').write_text(json.dumps(rec,indent=2,default=str)+'\n')
print(out.name,rec['computed'],rec.get('panels'),rec.get('reason',''),flush=True)
