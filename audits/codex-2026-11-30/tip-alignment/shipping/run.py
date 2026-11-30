"""Measure user-facing Automatic on the literal and geometry-adapted twins."""
import argparse
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time

root=Path(__file__).resolve().parent

def one(args):
    import numpy as np
    sys.path.insert(0,str(args.checkout.resolve()/'tools/GHOST'))
    sys.path.insert(0,str(root.parent/'detector'))
    from facing import plan_geometry
    from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
    from ghost_backend.execution.options import efficient_defaults,cpu_allocation_scope
    from ghost_backend.runs.quality import accuracy_target_policy
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
    f=args.frequency;tag=f'{f:g}-{args.preset}-{args.mesh}'; result_dir=root/'results'; result_dir.mkdir(exist_ok=True)
    start=time.monotonic(); txt=(root/'inputs/twin.geo').read_text(); gen=None
    if args.mesh=='detected': txt,gen=plan_geometry(txt,f,ppw=12,layers=6,gap_max_m=.001,use_projections=True)
    meta={'geometry_seconds':time.monotonic()-start,'detector':gen,'ghz':f,'preset':args.preset,'mesh':args.mesh}
    (result_dir/(tag+'.geo')).write_text(txt); policy=accuracy_target_policy(args.preset); meta['policy']=policy
    angles=np.arange(0,360,2);snap=build_geometry_snapshot(*parse_geometry(txt))
    try:
        with cpu_allocation_scope(1):
            res=solve_monostatic_rcs_2d_certified(geometry_snapshot=snap,frequencies_ghz=[f],elevations_deg=angles.tolist(),geometry_units='meters',mesh_convergence_policy=policy,execution_options=dict(efficient_defaults(),assembly_threads=1,blas_threads=1))
        md=res['metadata']; assert md['mesh_convergence_certified'] and md['quality_gate']['passed']
        fields={p:np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in res['co_solved_samples'][ch]]) for p,ch in [('TE','VV'),('TM','HH')]};np.savez_compressed(result_dir/(tag+'.npz'),angles=angles,**fields)
        meta.update(status='published',solver={k:md.get(k) for k in ['polynomial_degree','panel_count','mesh_convergence','adaptive_mesh','quality_gate','condition_est_max','dense_largest_system']})
    except ValueError as e:
        meta.update(status='refused',reason=str(e))
    meta.update(inner_wall=time.monotonic()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    (result_dir/(tag+'.json')).write_text(json.dumps(meta,indent=1,default=str)+'\n')

def run_suite(args):
    from itertools import product
    cases=list(product([4.,4.4],['standard','tight'],['original','detected']))+list(product([4.2,4.3,4.5],['standard'],['original','detected']))
    for freq,preset,mesh in cases:
        tag=f'{freq:g}-{preset}-{mesh}';dest=root/'results';dest.mkdir(exist_ok=True);log=dest/(tag+'.log');now=time.monotonic(); timeout=False; peak=0
        with log.open('w') as output:
            p=subprocess.Popen(['taskset','-c',str(args.cpu),sys.executable,str(Path(__file__).resolve()),str(args.checkout.resolve()),'--frequency',str(freq),'--preset',preset,'--mesh',mesh],stdout=output,stderr=subprocess.STDOUT,env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1'))
            while p.poll() is None:
                try:
                    info=Path(f'/proc/{p.pid}/status').read_text().splitlines();peak=max([peak]+[int(l.split()[1]) for l in info if l.startswith(('VmHWM:','VmRSS:'))])
                except (FileNotFoundError,ProcessLookupError): pass
                if time.monotonic()-now>90:
                    timeout=True;p.kill();p.wait();break
                time.sleep(.08)
        h=dict(exit=p.returncode,timed_out=timeout,wall_seconds=time.monotonic()-now,sampled_peak_mib=peak/1024)
        (dest/(tag+'.host.json')).write_text(json.dumps(h,indent=1)+'\n');print(tag,h,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('checkout',type=Path);parser.add_argument('--frequency',type=float);parser.add_argument('--preset',choices=['standard','tight']);parser.add_argument('--mesh',choices=['original','detected']);parser.add_argument('--cpu',type=int,default=2);args=parser.parse_args()
    if args.frequency is None:run_suite(args)
    else:one(args)
