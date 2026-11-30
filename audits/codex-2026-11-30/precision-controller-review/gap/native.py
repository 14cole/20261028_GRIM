"""One GHOST solve; persist both returned and observed diagnostic fields on rejection."""
import sys,json,time,resource,traceback,os
from pathlib import Path
import numpy as np
from fixtures import ANG,parts,loops,geo
root,kind,g,ghz,ppw,h,l,route,target,folder=sys.argv[1:];g,ghz,target=float(g),float(ghz),float(target);ppw,h,l=map(int,(ppw,h,l));out=Path(folder);out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(root).resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope,efficient_defaults
from ghost_backend.twod import solver
from ghost_backend.runs.quality import accuracy_target_policy
if kind=='old' and h==0:
    lines=Path(__file__).with_name('old.geo').read_text().splitlines();text='\n'.join(' '.join([*a.split()[:2],str(-ppw),*a.split()[3:]]) if a.startswith('properties:') else a for a in lines)+'\n'
else:
    base_kind='twin' if kind.startswith('twin_') else kind
    arrays=parts(base_kind,g,ghz,abs(h),l,align=h>0) if h else loops(base_kind,g)
    if kind=='twin_shift':
        # Reallocate the same submitted points along the two vertical faces while preserving the original endpoints.
        for j,v in enumerate(arrays):
            x=(max if j==0 else min)(v[:,0]); face=np.isclose(v[:,0],x,rtol=0,atol=1e-12)
            y=v[face,1]; low,high=y.min(),y.max(); mid=-.015 if j==0 else .020
            v[face,1]=np.interp(y,[low,mid,high],[low,mid+.0012,high])
    text=geo(arrays,1 if h else -ppw)
(out/'input.geo').write_text(text)
policy=accuracy_target_policy('standard');policy.update(complex_max_limit=target,complex_rms_limit=target/2,rms_limit_db=20*target,max_abs_limit_db=100*target,phase_rms_limit_deg=200*target,phase_max_limit_deg=1000*target)
policy['complex_max_limit']*=float(os.environ.get('GAP_MAX_SCALE','1'))
opts=dict(efficient_defaults(),assembly_threads=1,blas_threads=1)
if route=='B':
    assert any('research_small_job_p3' in f.read_text() for f in (Path(root)/'tools/GHOST/ghost_backend/twod').glob('*.py')), 'candidate controller absent'
    opts['research_small_job_p3']=True
if route.startswith('P'):
    opts.update(mesh_strategy='global',basis_order=int(route[1]),factorization='dense',mesh_grading=False)
steps=[];data={'angles':ANG}
def fields(r):return {pol:np.array([complex(row['rcs_amp_real'],row['rcs_amp_imag']) for row in r['co_solved_samples'][lab]]) for lab,pol in [('VV','TE'),('HH','TM')]}
orig=solver._finish_certified_2d_pair
def observe(b,f,pol):
    if set(b.get('co_solved_samples',{}))>={'VV','HH'}:
        bf,ff=fields(b),fields(f);bm,fm=b['metadata'],f['metadata'];ii=len(steps)
        data.update({f'{ii}_{part}_{p}':t for part,sol in [('base',bf),('fine',ff)] for p,t in sol.items()})
        steps.append(dict(p=[bm.get('polynomial_degree'),fm.get('polynomial_degree')],panels=[bm.get('panel_count'),fm.get('panel_count')],change={p:float(max(abs(bf[p]-ff[p]))/max(abs(ff[p]))) for p in bf},condition=[m.get('condition_est_max') for m in (bm,fm)]))
    return orig(b,f,pol)
if os.environ.get('GAP_OBSERVE','1')=='1':solver._finish_certified_2d_pair=observe
t=time.perf_counter();r=dict(kind=kind,g=g,ghz=ghz,ppw=ppw,h=h,l=l,route=route,target=target,policy=policy)
try:
    snap=build_geometry_snapshot(*parse_geometry(text)); kwargs=dict(geometry_snapshot=snap,frequencies_ghz=[ghz],elevations_deg=ANG.tolist(),geometry_units='meters',execution_options=opts)
    with cpu_allocation_scope(1):
        if route.startswith('P'): ans=solver.solve_monostatic_rcs_2d(**kwargs,strict_quality_gate=True,compute_condition_number=True)
        else:ans=solver.solve_monostatic_rcs_2d_certified(**kwargs,mesh_convergence_policy=policy)
    md=ans['metadata'];r.update(published=True,metadata={k:md.get(k) for k in ('adaptive_mesh','panel_count','polynomial_degree','mesh_convergence_certified','mesh_convergence','quality_gate','condition_est_max')});data.update(fields(ans));assert md['quality_gate']['passed'];assert route.startswith('P') or md['mesh_convergence_certified']
except Exception as e:r.update(published=False,reason=f'{type(e).__name__}: {e}',traceback=traceback.format_exc())
r.update(observed=(os.environ.get('GAP_OBSERVE','1')=='1'),steps=steps,wall_s=time.perf_counter()-t,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(out/'record.json').write_text(json.dumps(r,default=str,indent=1)+'\n');np.savez_compressed(out/'fields.npz',**data);print(out,r['published'],str(r.get('reason',''))[:110],steps and steps[-1],flush=True)
