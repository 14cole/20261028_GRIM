"""Equal field-change acceptance schedule for publicly callable GHOST Dense and Compressed."""
from pathlib import Path
import argparse, json, os, resource, sys, time
import numpy as np

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('repo',type=Path)
p.add_argument('case',choices=['regular32','asymmetric','near_gap'])
p.add_argument('route',choices=['dense','compressed'])
p.add_argument('repeat',type=int)
p.add_argument('--max-sub',type=int,default=64)
args=p.parse_args()
root=Path(__file__).resolve().parent
folder=root/'matched'/f'{args.case}_{args.route}_{args.repeat}'
folder.mkdir(exist_ok=False)
sys.path.insert(0,str(args.repo.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.twod import solver
from ghost_backend.twod.samples import compact_samples
from ghost_backend.io.solver_export import export_solver_result

targets=[0.001,0.0001]
streak={v:0 for v in targets}; accepted={}; levels=[]; previous=None
opts=dict(factorization=args.route,basis_order=2,mesh_strategy='global',assembly_threads=1,blas_threads=1,rhs_compression='auto',angle_batch_size=256)
begin=time.perf_counter()
src=(root.parent/'fixtures'/(args.case+'.geo')).read_text()
fixture=json.loads((root.parent/'fixtures'/(args.case+'.json')).read_text())
asc=np.array(fixture['angles_deg'])
assert len(asc)==180 and np.array_equal(asc,np.arange(0,360,2))
s=4
while s<=args.max_sub and len(accepted)<len(targets):
    start=time.perf_counter()
    text=src.replace(' 1 0 1 0\n',f' {s} 0 1 0\n')
    assert sum(line.startswith('properties:') and line.split()[2]==str(s) for line in text.splitlines())==2
    snap=build_geometry_snapshot(*parse_geometry(text))
    with compact_samples(),cpu_allocation_scope(1):
        result=solver.solve_monostatic_rcs_2d(snap,[fixture['frequency_ghz']],asc.tolist(),geometry_units='meters',
            strict_quality_gate=True,compute_condition_number=True,execution_options=opts)
    meta=result['metadata']
    assert meta['quality_gate']['passed'] and meta['polarization_mapping']=={'VV':'TE','HH':'TM'}
    fields={}
    for pol,tab in zip(('TE','TM'),(result['samples'].first,result['samples'].second)):
        data=tab.data[:len(tab)]
        assert np.array_equal(data[:,1],asc)
        fields[pol]=(data[:,5]+1j*data[:,6]).copy()
    errs={} if previous is None else {p:float(np.max(abs(previous[p]-f))/np.max(abs(f))) for p,f in fields.items()}
    maxerr=max(errs.values()) if errs else None
    meet=[]
    for tol in targets:
        if tol in accepted: continue
        streak[tol]=(streak[tol]+1 if maxerr is not None and maxerr<=tol/2 else 0)
        if streak[tol]>=2: meet.append(tol)
    if meet:
        output=folder/f's{s}.grim'
        export_solver_result(result,str(output),source_path=args.case+'.geo')
    # Total cumulative wall includes required parsing, selection, quality checks and
    # preceding level solves/exports. The per-level research NPZ/JSON archive writes
    # are optionally excluded by subtracting their measured duration from 'begin'.
    elapsed=time.perf_counter()-begin
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    row=dict(sub=s,panels=meta['panel_count'],unknowns=meta['dense_largest_system'],
        level_s=time.perf_counter()-start,cumulative_s=elapsed,peak_mib=peak,changes=errs,
        threshold_hits=meet,residual_max=meta['residual_norm_max'],solver=meta['solver_method'],degree=meta.get('polynomial_degree'),
        compressed=[dict(operator=f['compressed'],dense_fallbacks=sum(p.get('dense_fallbacks',0) for p in f.get('preconditioners',[])),gmres=f.get('gmres_columns')) for f in meta.get('compressed_factors',[])])
    levels.append(row)
    for tol in meet: accepted[tol]=row
    archive=time.perf_counter()
    np.savez_compressed(folder/f's{s}.npz',angles_deg=asc,**fields)
    (folder/'record.json').write_text(json.dumps(dict(case=args.case,route=args.route,repeat=args.repeat,targets=targets,options=opts,
        cap_sub=args.max_sub,levels=levels,accepted=accepted,all_targets_met=len(accepted)==len(targets)),indent=2)+'\n')
    print(folder.name,s,row['unknowns'],round(elapsed,3),round(peak,1),maxerr,'targets',meet,flush=True)
    begin+=time.perf_counter()-archive
    previous=fields
    del result,meta,data,tab,snap,fields
    s*=2
