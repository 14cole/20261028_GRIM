"""One fresh process. Common timer starts at .geo read and ends after identical NPZ export."""
import argparse, json, os, platform, resource, sys, time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('checkout',type=Path);p.add_argument('geometry',type=Path);p.add_argument('freq',type=float)
p.add_argument('route',choices=['modes','production','p3','enrich']);p.add_argument('L',type=int);p.add_argument('out',type=Path)
a=p.parse_args()
import numpy as np,scipy
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.runs.inputs import load_geometry_snapshot
if a.route in ('modes','enrich'): from modes import recognize,solve
else:
    from ghost_backend.runs.setup import DEFAULT_QUALITY,two_d_request
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.runs.quality import accuracy_target_policy
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified, solve_monostatic_rcs_2d
    from ghost_backend.io.solver_export import export_solver_result
angles=np.arange(0,360,2);a.out.parent.mkdir(exist_ok=True,parents=True)
t=time.perf_counter();cpu=time.process_time();snap,base=load_geometry_snapshot(str(a.geometry.resolve()),{})
if a.route in ('modes','enrich'):
    bodies=recognize(snap); history=[]; passed=0
    if a.route=='enrich':
        previous=None
        for L in (8,12,18,26,38,54,72,80):
            fields,metrics=solve(bodies,a.freq,angles,L)
            if previous is not None:
                changes={k:float(max(abs(fields[k]-previous[k]))/max(abs(fields[k]))) for k in fields}
                passed=passed+1 if max(changes.values())<=1e-6 else 0
                history.append(dict(L=L,changes=changes))
            if passed>=2: break
            previous=fields
        if passed<2: raise RuntimeError('two successive mode refinements did not stabilize')
    else:
        L=a.L; fields,metrics=solve(bodies,a.freq,angles,L)
    more={'scaled_system_dimension':len(bodies)*(2*L+1),'linear':metrics,'max_chord_sag_um':1e6*max(b.sag for b in bodies),'last_L':L,'history':history}
else:
    req=two_d_request([a.freq],angles,'meters',True,'standard','monostatic',None)
    req['execution_options'].update(assembly_threads=1,blas_threads=1)
    common=dict(geometry_units='meters',material_base_dir=base,execution_options=req['execution_options'])
    with cpu_allocation_scope(1):
        if a.route=='p3':
            for seg in snap['segments']: seg['properties'][1]=str(a.L)
            req['execution_options'].update(basis_order=3,mesh_strategy='global',mesh_grading=False,factorization='dense')
            r=solve_monostatic_rcs_2d(snap,[a.freq],angles.tolist(),**common)
        else:
            r=solve_monostatic_rcs_2d_certified(snap,[a.freq],angles.tolist(),mesh_convergence_policy=accuracy_target_policy('standard'),solver_method=req['solver_method'],quality_thresholds=DEFAULT_QUALITY,**common)
    m=r['metadata']
    export_solver_result(r,str(a.out.with_suffix('.grim')),source_path=a.geometry.name)
    with np.load(a.out.with_suffix('.grim')) as z:
        assert np.array_equal(angles,z['azimuths']) and list(z['polarizations'])==['VV','HH']
        fields={'TE':z['rcs_complex'][:,0,0,0],'TM':z['rcs_complex'][:,0,0,1]}
    more={key:m.get(key) for key in ('panel_count_max','dense_largest_system','polynomial_degree','mesh_convergence_certified','condition_est_max')}
    more.update(quality=m['quality_gate']['passed'],backend=(m.get('backend_selection') or {}).get('selected',m['execution_options']['factorization']))
np.savez_compressed(a.out.with_suffix('.npz'),angles=angles,**fields)
row=dict(geometry=a.geometry.name,freq_GHz=a.freq,method=a.route,L=a.L,read_to_field_export_s=time.perf_counter()-t,cpu_s=time.process_time()-cpu,
         peak_process_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,python=platform.python_version(),scipy=scipy.__version__,**more)
a.out.with_suffix('.json').write_text(json.dumps(row,indent=2)+'\n')
print(a.out.stem,'%.4fs'%row['read_to_field_export_s'],row['peak_process_MiB'],flush=True)
