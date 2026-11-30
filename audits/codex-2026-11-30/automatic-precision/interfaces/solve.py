"""Shipping Automatic workflow with an observational tap at the convergence decision."""
import argparse,json,time,resource,sys,traceback,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('checkout',type=Path);p.add_argument('case');p.add_argument('freq',type=float)
p.add_argument('policy');p.add_argument('--factor',type=float,default=1.5)
p.add_argument('--route',choices=['automatic','dense','compressed'],default='automatic')
p.add_argument('--order',type=int,default=0,help='Use global fixed polynomial order for an independent alternative certification pair')
p.add_argument('--ppw',type=int,default=0,help='Minimum native mesh points per wavelength override if supported')
p.add_argument('--six-limits',action='store_true',help='Use all six scaled limits from the follow-up policy')
p.add_argument('--unobserved',action='store_true',help='Use the untouched convergence decision without observation')
a=p.parse_args();root=Path(__file__).resolve().parent
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import automatic_run,cpu_allocation_scope,execution_scope
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.execution.recovery_export import export_run
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.twod import solver
angles=np.arange(0.,360.,2.)
name=f'{a.case}-{a.freq:g}-{a.policy}-{a.factor:g}'+(f'-globalP{a.order}' if a.order else '')+(f'-{a.route}' if a.route!='automatic' else '')
if a.six_limits:name+='-six'
if a.ppw:name+=f'-w{a.ppw}'
if a.unobserved:name+='-direct'
out=root/'results'/name;out.mkdir(parents=True,exist_ok=False)
ex=automatic_run('monostatic')
opt=dict(ex['execution_options'],assembly_threads=1,blas_threads=1,factorization=a.route)
if a.order:opt.update(mesh_strategy='global',basis_order=a.order)
policy=accuracy_target_policy(a.policy if a.policy in ('standard','tight') else 'tight')
if a.policy not in ('standard','tight'):
    tol=float(a.policy)
    policy.update(complex_max_limit=tol,complex_rms_limit=tol*.5)
    if a.six_limits:policy.update(rms_limit_db=20*tol,max_abs_limit_db=100*tol,phase_rms_limit_deg=200*tol,phase_max_limit_deg=1000*tol)
policy['fine_factor']=a.factor
geometry_file=root/'geometries'/f'{a.case}.geo'
if a.ppw:
    lines=geometry_file.read_text().splitlines()
    for idx,line in enumerate(lines):
        if line.startswith('properties:'):
            tokens=line.split();assert tokens[2]=='0';tokens[2]=str(-a.ppw);lines[idx]=' '.join(tokens)
    geometry_file=out/'input.geo';geometry_file.write_text('\n'.join(lines)+'\n')
fields={'angles':angles};steps=[];full=solver._finish_certified_2d_pair
def values(r):
    ret={}
    for label,pol in [('VV','TE'),('HH','TM')]:
        table=r['co_solved_samples'][label]
        ar=np.array([[row['theta_scat_deg'],row['rcs_amp_real'],row['rcs_amp_imag'],row['linear_residual']] for row in table])
        assert np.array_equal(ar[:,0],angles) and np.isfinite(ar).all()
        ret[pol]=ar[:,1]+1j*ar[:,2]
        ret[pol+'_residual']=ar[:,3]
    return ret
def observe(base,fine,limits):
    idx=len(steps)
    pre=values(base);post=values(fine)
    meta=[v['metadata'] for v in (base,fine)]
    d={k:float(max(abs(pre[k]-post[k]))/max(abs(post[k]))) for k in ('TE','TM')}
    row=dict(index=idx,policy=limits,change=d,panels=[q['panel_count'] for q in meta],dofs=[q.get('dense_largest_system') for q in meta],p=[q.get('polynomial_degree') for q in meta],condition=[q.get('condition_est_max') for q in meta],backend=[q.get('linear_backend') for q in meta])
    for code,v in [('base',pre),('fine',post)]:
        fields.update({f'{idx}_{code}_{k}':x for k,x in v.items()})
    steps.append(row)
    try:
        res=full(base,fine,limits)
        row['accepted']=True
        return res
    except Exception as e:
        row.update(accepted=False,message=str(e))
        raise
if not a.unobserved:solver._finish_certified_2d_pair=observe
t=time.perf_counter()
record=dict(case=a.case,ghz=a.freq,policy=policy,options=opt,name=name)
try:
    snap,material_dir=load_geometry_snapshot(str(geometry_file),{})
    kwargs=dict(geometry_snapshot=snap,material_base_dir=material_dir,frequencies_ghz=[a.freq],elevations_deg=angles.tolist(),geometry_units='meters',max_panels=100000,solver_method=ex['solver_method'],mesh_convergence_policy=policy)
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        recovery=RecoveryRun.create(td,kwargs,opt,ex['lu_precision'],True,source_path=str(geometry_file))
        with cpu_allocation_scope(1),execution_scope(opt,limit_blas=True):
            result=run_fresh(solver.solve_monostatic_rcs_2d_certified,kwargs,opt,ex['lu_precision'],True,frequency_workers=1,recovery=recovery)
        export_run(result,[str(out/'output.grim')],lambda one,dest:export_solver_result(one,dest,source_path=geometry_file.name))
        stored=recovery.load(a.freq)
        fields.update(values(stored))
        meta=stored['metadata']
    assert meta['quality_gate']['passed'] and meta['mesh_convergence_certified']
    with np.load(out/'output.grim') as z:
        for j,label in enumerate(z['polarizations']):
            assert np.array_equal(z['rcs_complex'][:,0,0,j],fields[{'VV':'TE','HH':'TM'}[label]])
    record.update(accepted=True,meta=meta)
except Exception as e:
    record.update(accepted=False,message=str(e),error_type=type(e).__name__,traceback=traceback.format_exc(),failure=getattr(e,'evidence',None))
record.update(steps=steps,seconds=time.perf_counter()-t,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
np.savez_compressed(out/'fields.npz',**fields)
def encode(v):
 if isinstance(v,np.ndarray):return v.tolist()
 if isinstance(v,np.generic):return v.item()
 return str(v)
(out/'record.json').write_text(json.dumps(record,default=encode,separators=(',',':'))+'\n')
print(name,record['accepted'],len(steps),round(record['seconds'],2),round(record['peak_mib']),record.get('message','')[:120],flush=True)
