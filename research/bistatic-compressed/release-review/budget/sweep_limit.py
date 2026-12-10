import argparse, sys, json, time, threading, os, contextlib, math
from pathlib import Path
import numpy as np
import psutil

def run(a):
    sys.path.insert(0,str((Path(a.root)/'tools/GHOST').resolve()))
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.options import automatic_run, cpu_allocation_scope,execution_scope
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey
    geo=Path(a.root)/'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo'
    snap, base = load_geometry_snapshot(str(geo.resolve()),{})
    snap['segments'][0]['properties'][1]='5'
    cfg=dict(automatic_run('bistatic',ram_budget_gib=a.budget)['execution_options'],factorization=a.mode,
             basis_order=1,assembly_threads=1,blas_threads=1,mesh_grading=False)
    freqs=[round(.22+.01*i,2) for i in range(a.n)]
    args=dict(geometry_snapshot=snap, material_base_dir=base, geometry_units='meters',
              frequencies_ghz=freqs,incidence_angles_deg=np.linspace(-170,170,a.inc).tolist(),
              observation_angles_deg=np.linspace(-178.5,178.5,a.obs).tolist())
    proc=psutil.Process(); stop=threading.Event()
    rec=dict(root=a.root, budget_gib=a.budget, worker=a.worker, grid=[a.inc,a.obs], requested_freqs=freqs,mode=a.mode,
             compact=a.compact,baseline_mib=proc.memory_info().rss/2**20)
    peak=0; start=time.monotonic()
    def sample():
        nonlocal peak
        while not stop.is_set():
            rss=proc.memory_info().rss
            for p in proc.children(recursive=True):
                try: rss+=p.memory_info().rss
                except psutil.Error: pass
            peak=max(peak,rss);stop.wait(.015)
    sampler=threading.Thread(target=sample,daemon=True);sampler.start()
    try:
        with cpu_allocation_scope(2), (compact_samples() if a.compact else contextlib.nullcontext()):
            if a.worker<0:
                result=solve_bistatic_rcs_2d_survey(**args,execution_options=cfg)
            else:
                result=run_fresh(solve_bistatic_rcs_2d_survey,args,cfg,'double',False,frequency_workers=a.worker)
        rec.update(status='published',row_counts={p:len(rows) for p,rows in result['co_solved_samples'].items()},
                   first=[result['co_solved_samples']['VV'][0][k] for k in ['frequency_ghz','theta_inc_deg','theta_scat_deg']],
                   last=[result['co_solved_samples']['VV'][-1][k] for k in ['frequency_ghz','theta_inc_deg','theta_scat_deg']],
                   scheduler=result['metadata'].get('frequency_execution',{}))
    except MemoryError as exc:
        rec.update(status='refused',error=str(exc))
    finally:
        stop.set(); sampler.join();rec.update(peak_tree_mib=peak/2**20,elapsed=time.monotonic()-start)
        Path(a.out).write_text(json.dumps(rec,indent=2)+'\n')
        print(rec,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out');p.add_argument('--root',required=True)
    p.add_argument('--n',type=int,default=8);p.add_argument('--inc',type=int,default=120);p.add_argument('--obs',type=int,default=600)
    p.add_argument('--budget',type=float,default=.6);p.add_argument('--worker',type=int,default=-1);p.add_argument('--mode',default='compressed');p.add_argument('--compact',action='store_true')
    run(p.parse_args())
