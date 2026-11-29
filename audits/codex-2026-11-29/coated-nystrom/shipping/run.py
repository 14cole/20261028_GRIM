"""Fresh shipping certified monostatic run with recovery and real GRIM-file export."""
from pathlib import Path
from collections import defaultdict
from functools import wraps
import argparse, contextlib, json, os, resource, sys, tempfile, time, traceback

import numpy as np

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('repo',type=Path)
ap.add_argument('case',choices=['regular32','asymmetric','near_gap'])
ap.add_argument('route',choices=['dense','compressed','automatic'])
ap.add_argument('angles',type=int,choices=[180,360])
ap.add_argument('repeat',type=int)
ap.add_argument('--fixtures',type=Path,help='Folder with CASE.json and CASE_auto.geo; defaults to ../fixtures.')
ap.add_argument('--output',type=Path,help='Output folder for raw .grim, numeric .npz and per-run .json; defaults to ./results.')
ap.add_argument('--trace',action='store_true',help='Count individual native-kernel wrapper calls, outside timed replication series.')
args=ap.parse_args()
root=Path(__file__).resolve().parent
geo=(args.fixtures or root.parent/'fixtures').resolve()/(args.case+'_auto.geo')
spec=json.loads(geo.with_name(args.case+'.json').read_text())
inc=np.arange(0,360,360//args.angles,dtype=int)
freq=float(spec['frequency_ghz'])
out=(args.output or root/'results').resolve()
out.mkdir(exist_ok=True,parents=True)
base=out/f'{args.case}_{args.route}_{args.angles}_r{args.repeat}'
sys.path.insert(0,str(args.repo.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import automatic_run, cpu_allocation_scope, execution_scope
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.execution.recovery_export import export_run
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.twod import solver
from ghost_backend.twod.assembly.native import far, near, table

count=defaultdict(lambda:{'success':0,'declined':0})
if args.trace:
    for mod,attrs in ((near,['box_arguments','box_blocks','thin_analytic','thin_squares','thin_remainder','thin_contract']),
                      (far,['far_block','scatter_columns','scatter_tile']), (table,['evaluate'])):
        for name in attrs:
            fun=getattr(mod,name)
            def traced(*a,_fun=fun,_n=name,**k):
                ans=_fun(*a,**k)
                count[_n]['declined' if ans is None or ans is False else 'success']+=1
                return ans
            setattr(mod,name,traced)

def serial(x):
    if isinstance(x,np.generic): return x.item()
    if isinstance(x, np.ndarray): return x.tolist()
    raise TypeError(str(type(x)))

opts=automatic_run('monostatic')
ex=dict(opts['execution_options'],factorization=args.route,assembly_threads=1,blas_threads=1)
policy=accuracy_target_policy('standard')
runinfo=dict(case=args.case,route=args.route,angles=args.angles,repeat=args.repeat,options=ex,policy=policy,trace=args.trace)
start=time.perf_counter()
try:
    geometry,material_dir=load_geometry_snapshot(str(geo),{})
    arg=dict(geometry_snapshot=geometry,material_base_dir=material_dir,frequencies_ghz=[freq],elevations_deg=inc.tolist(),geometry_units='meters',solver_method=opts['solver_method'],max_panels=100000,mesh_convergence_policy=policy)
    with tempfile.TemporaryDirectory() as tmp:
        rec=RecoveryRun.create(tmp,arg,ex,opts['lu_precision'],True,source_path=str(geo))
        with cpu_allocation_scope(1),execution_scope(ex,limit_blas=True):
            result=run_fresh(solver.solve_monostatic_rcs_2d_certified,arg,ex,opts['lu_precision'],True,frequency_workers=1,recovery=rec)
        export_run(result,[str(base.with_suffix('.grim'))],lambda single,dest:export_solver_result(single,dest,source_path=geo.name))
        elapsed=time.perf_counter()-start
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
        stored=rec.load(freq)
        meta=stored['metadata']
        pol=stored['co_solved_samples']
        with np.load(base.with_suffix('.grim'),allow_pickle=False) as g:
            np.testing.assert_array_equal(g['azimuths'],inc)
            arr={}
            for i,lbl in enumerate(g['polarizations']):
                er=g['rcs_complex'][:,0,0,i]
                t=pol[lbl]
                if hasattr(t,'data') and isinstance(t.data,np.ndarray):
                    tt=t.data[:len(t)].copy()
                else:
                    from ghost_backend.twod.samples import FIELDS
                    tt=np.array([[v[k] for k in FIELDS] for v in t])
                assert np.isfinite(tt).all()
                order=np.argsort(tt[:,1])
                np.testing.assert_allclose(tt[order,1],inc)
                np.testing.assert_array_equal(tt[order,5]+1j*tt[order,6],er)
                arr['table_'+lbl]=tt[order]; arr[lbl]=er; arr[{'VV':'TE','HH':'TM'}[lbl]]=er
            np.savez_compressed(base.with_suffix('.npz'),angles_deg=inc,**arr)
        assert meta['quality_gate']['passed'] and meta['mesh_convergence_certified'],meta['quality_gate']
        runinfo.update(success=True,wall_s=elapsed,peak_rss_mib=peak,
            metadata=meta,trace_counts=dict(count),kernel_libraries_loaded=sorted({s.split('/')[-1].strip() for s in Path('/proc/self/maps').read_text().splitlines() if 'libghost_' in s}))
except Exception as error:
    runinfo.update(success=False,wall_s=time.perf_counter()-start,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        error=str(error),traceback=traceback.format_exc(),trace_counts=dict(count),failure_evidence=getattr(error,'evidence',None))
base.with_suffix('.json').write_text(json.dumps(runinfo,default=serial,indent=1)+'\n')
print(base.name,runinfo['success'],round(runinfo['wall_s'],3),round(runinfo['peak_rss_mib'],1),runinfo.get('error',''),flush=True)
