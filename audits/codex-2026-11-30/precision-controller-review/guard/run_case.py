"""Preflight the real flagged first mesh and call the same public solver uninstrumented."""
import argparse,json,resource,sys,time
from pathlib import Path
start=time.monotonic()
import numpy as np
p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('case');a=p.parse_args();root=Path(__file__).resolve().parent
case=next(r for r in json.loads((root/'cases.json').read_text()) if r['key']==a.case)
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod import solver,adaptivity
from ghost_backend.twod.adaptive_geometry import protected_vertices

class Captured(BaseException):pass

text=(root/'fixtures'/case['geo']).read_text();snap=build_geometry_snapshot(*parse_geometry(text));angles=np.arange(0.,360.,2.); t=case['target']; opts=dict(efficient_defaults(),research_small_job_p3=True,assembly_threads=1,blas_threads=1)
policy=dict(complex_max_limit=t,complex_rms_limit=t*.5,phase_max_limit_deg=1000*t,phase_rms_limit_deg=200*t,rms_limit_db=20*t,max_abs_limit_db=100*t,fine_factor=1.5)
progress=[]
def observe(done,total,msg):
    if 'submitted' in str(msg).lower() or 'adaptive mesh:' in str(msg).lower():
        if msg not in progress:progress.append(msg)
kw=dict(geometry_snapshot=snap,geometry_units='meters',frequencies_ghz=[case['frequency']],elevations_deg=angles.tolist(),execution_options=opts,mesh_convergence_policy=policy,progress_callback=observe)
protected=protected_vertices(snap,1);original=solver._build_panels
mesh={};record=dict(case=case,policy=policy)
def capture(*args,**kwargs):
    panels=original(*args,**kwargs);rays={}
    for panel in panels:
        for x,y in [(panel.p0,panel.p1),(panel.p1,panel.p0)]:
            if protected.at(x):
                vec=np.asarray(y)-x;h=float(np.linalg.norm(vec));direction=vec/h
                key=panel.name+'|'+' '.join('%.8f'%v for v in x)+'|'+' '.join('%.6f'%(0. if abs(v)<.5e-6 else v) for v in direction)
                if key in rays:raise ValueError('coincident corner ray '+key)
                rays[key]=h
    if not rays:raise ValueError('no protected physical vertices')
    mesh.update(panels=len(panels),rays=rays);raise Captured
with cpu_allocation_scope(1):
    t0=time.monotonic();solver._build_panels=capture
    try:solver.solve_monostatic_rcs_2d_certified(**kw)
    except Captured:pass
    except Exception as exc:record['preflight_failure']=type(exc).__name__+': '+str(exc)
    finally:solver._build_panels=original
    record['preflight_wall']=time.monotonic()-t0;record['preflight']=mesh
    progress.clear();t0=time.monotonic()
    try:
        r=solver.solve_monostatic_rcs_2d_certified(**kw);m=r['metadata'];fields={'angles':angles}
        for ch,pol in [('VV','TE'),('HH','TM')]:fields[pol]=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in r['co_solved_samples'][ch]])
        np.savez_compressed(root/'results'/(a.case+'.npz'),**fields)
        record.update(status='published',strategy=(m.get('adaptive_mesh') or {}).get('strategy'),degree=m.get('polynomial_degree'),certified=m.get('mesh_convergence_certified'),quality=m.get('quality_gate'),adaptive=m.get('adaptive_mesh'),condition=m.get('condition_est_max'))
        assert record['certified'] and record['quality']['passed']
    except Exception as exc:record.update(status='refused',reason=type(exc).__name__+': '+str(exc))
    record['solve_wall']=time.monotonic()-t0
record.update(messages=progress,wall=time.monotonic()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(root/'results'/(a.case+'.json')).write_text(json.dumps(record,indent=1,default=str)+'\n')
print(a.case,record['status'],record.get('strategy'),round(record['wall'],2),record.get('reason','')[:75],flush=True)
